"""Single-guild campaign controller. One existing channel, one bot-owned message."""
import asyncio
from datetime import datetime
from io import BytesIO
import json
import logging
import discord
from discord import app_commands
from discord.ext import tasks
from .art import snapshot

LOG=logging.getLogger(__name__)
NO_MENTIONS=discord.AllowedMentions.none()
GOLD=0xC5A572
GATHERING=("Somewhere among these stars is a light that belongs to you.\n\n"
           "You don't need to be the loudest voice in the room. You are already part of our universe.\n\n"
           "Watch our shared sky gather as the new year approaches. Star discovery and connections unlock at midnight.")
NEW_YEAR=("Some of us arrived years ago.\nSome of us only just found our way here.\n"
          "Some shine loudly. Others shine quietly.\n\nBut every light belongs to this sky.\n\n"
          "**Happy New Year, Black Python Devs.**")

class Portal(discord.ui.View):
    def __init__(self,url,activity=False,guild_id=None):
        super().__init__(timeout=None)
        if activity:
            button=discord.ui.Button(label="Enter the Kotobuki universe",
                style=discord.ButtonStyle.primary,custom_id="kotobuki:launch:v1")
            async def launch(i):
                if i.guild_id!=int(guild_id):
                    await i.response.send_message("This experience belongs to our community.",ephemeral=True)
                    return
                await i.response.launch_activity()
            button.callback=launch
            self.add_item(button)
        else:
            self.add_item(discord.ui.Button(label="Enter the Kotobuki universe",emoji="✦",style=discord.ButtonStyle.link,url=url))

def make_embed(phase, stats, config, preview=False):
    title="The Sky We Share" if phase=="gathering" else "Happy New Year, Black Python Devs"
    description=GATHERING if phase=="gathering" else NEW_YEAR
    if phase=="gathering":
        target=int(config.target.timestamp())
        description+=f"\n\nOur next chapter begins <t:{target}:R>."
    if phase=="eternal":description+="\n\nThe sky remains as our community keepsake."
    embed=discord.Embed(title=("PREVIEW · " if preview else "")+title,description=description,color=GOLD)
    for label,key in [("Stars in our universe","stars"),("Stars awakened","awakened"),("Unexpected encounters","encounters"),
                      ("Light exchanged","waves"),("New connections","connections")]:
        value=stats[key]+stats["lights"] if key=="waves" else stats[key]
        embed.add_field(name=label,value=f"{value:,}",inline=True)
    embed.set_image(url="attachment://kotobuki-sky.png")
    embed.set_footer(text="KOTOBUKI · THE SKY WE SHARE · BLACK PYTHON DEVS")
    return embed

class KotobukiBot(discord.Client):
    def __init__(self,config,store):
        intents=discord.Intents.none()
        intents.guilds=True;intents.members=True
        super().__init__(intents=intents,allowed_mentions=NO_MENTIONS,
                         member_cache_flags=discord.MemberCacheFlags.none(),chunk_guilds_at_startup=False)
        self.config,self.store=config,store
        self.lock=asyncio.Lock()
        self.tree=app_commands.CommandTree(self)
        self.group=app_commands.Group(name="kotobuki",description="The Sky We Share campaign controls")
        self.add_commands()
        self.tree.add_command(self.group,guild=discord.Object(id=int(config.guild_id)))
        self.tree.error(self.command_error)
    async def on_ready(self):
        LOG.info("Kotobuki is online as %s", self.user)
    async def setup_hook(self):
        await self.tree.sync(guild=discord.Object(id=int(self.config.guild_id)))
        if self.config.activity:self.add_view(self.portal())
        self.tick.start()
        self.member_sync.start()
    def portal(self):
        view=Portal(self.config.base_url,self.config.activity,self.config.guild_id)
        if self.config.rehearsal:
            for item in view.children:
                if not isinstance(item,discord.ui.Button) or item.style==discord.ButtonStyle.link:
                    continue
                original=item.callback
                async def guarded(interaction, original=original):
                    if interaction.guild_id!=int(self.config.guild_id) or interaction.user.id not in self.config.rehearsal_users:
                        await interaction.response.send_message("The sky is currently being rehearsed. Please return later.",ephemeral=True)
                        return
                    await original(interaction)
                item.callback=guarded
        return view
    async def close(self):
        self.tick.cancel();self.member_sync.cancel()
        await super().close()
    async def check_admin(self,i):
        return i.guild_id==int(self.config.guild_id) and (i.permissions.administrator or i.user.id in self.config.admins)
    async def command_error(self,i,error):
        msg="Only configured Kotobuki operators can use this command." if isinstance(error,app_commands.CheckFailure) else "Kotobuki could not complete that operation. Check the local bot log."
        LOG.warning("Command failure: %s", getattr(error, "original", error))
        try:
            if i.response.is_done():await i.followup.send(msg,ephemeral=True,allowed_mentions=NO_MENTIONS)
            else:await i.response.send_message(msg,ephemeral=True,allowed_mentions=NO_MENTIONS)
        except discord.HTTPException:pass
    async def refresh_members(self):
        guild=self.get_guild(int(self.config.guild_id))
        if not guild:raise RuntimeError("Configured guild unavailable.")
        profiles=[]
        async for m in guild.fetch_members(limit=None):
            if m.bot or m.pending:
                continue
            avatar=str(m.display_avatar.url)
            if not avatar.startswith("https://cdn.discordapp.com/"):
                avatar=None
            profiles.append((str(m.id),m.display_name,"@"+m.name,avatar))
        # Reconcile profiles atomically after complete successful enumeration.
        count=await asyncio.to_thread(self.store.sync_members,[p[0] for p in profiles],profiles)
        LOG.info("Synced %d eligible member stars",count)
        return count
    @tasks.loop(hours=6)
    async def member_sync(self):
        try:
            async with self.lock:
                await self.refresh_members()
        except Exception as exc: LOG.warning("Member sync failed; previous membership retained: %s",type(exc).__name__)
    @member_sync.before_loop
    async def before_members(self):await self.wait_until_ready()
    async def on_raw_member_remove(self,payload):
        # Raw event works with the disabled member cache. Full sync is the fallback.
        if payload.guild_id==int(self.config.guild_id):
            async with self.lock:
                await asyncio.to_thread(self.store.deactivate,payload.user.id)
    async def payload(self,phase=None,preview=False):
        phase=phase or self.config.phase()
        stats=await asyncio.to_thread(self.store.stats)
        stars=await asyncio.to_thread(self.store.public_art)
        day=datetime.now(self.config.timezone).date().isoformat()
        data=await asyncio.to_thread(snapshot,stars,stats,phase,day,preview)
        return (make_embed(phase,stats,self.config,preview),
                discord.File(BytesIO(data),filename="kotobuki-sky.png",description=f"Community sky: {stats['stars']} stars, {stats['awakened']} awakened."),
                stats,data)
    async def message(self,s):
        if not s.get("channel_id") or not s.get("message_id"):raise RuntimeError("Run /kotobuki setup first.")
        guild=self.get_guild(int(self.config.guild_id))
        if guild is None:raise RuntimeError("Guild unavailable.")
        channel=guild.get_channel(int(s["channel_id"]))
        if channel is None:raise RuntimeError("Configured channel unavailable.")
        message=await channel.fetch_message(int(s["message_id"]))
        if message.author.id!=self.user.id:raise RuntimeError("Stored announcement is not bot-owned.")
        return message
    async def refresh(self):
        s=await asyncio.to_thread(self.store.settings)
        message=await self.message(s)
        phase=self.config.phase(); now=datetime.now(self.config.timezone)
        embed,file,stats,data=await self.payload(phase)
        # Replace attachment rather than send a separate message. No pings.
        await message.edit(embed=embed,attachments=[file],view=self.portal(),allowed_mentions=NO_MENTIONS)
        day=now.date().isoformat()
        await asyncio.to_thread(self.store.save_snapshot,day,data,json.dumps(stats))
        await asyncio.to_thread(self.store.settings_set,last_day=day,last_phase=phase)
        return message
    @tasks.loop(seconds=60)
    async def tick(self):
        try:
            async with self.lock:
                s=await asyncio.to_thread(self.store.settings)
                if s.get("state")!="running":return
                now=datetime.now(self.config.timezone);phase=self.config.phase(now)
                if now<self.config.launch:return
                if phase!=s.get("last_phase") or (now.hour>=self.config.daily_hour and s.get("last_day")!=now.date().isoformat()):
                    await self.refresh()
                if phase=="eternal":
                    await asyncio.to_thread(self.store.settings_set,state="complete")
        except Exception as exc:LOG.warning("Scheduled update skipped; will retry: %s",type(exc).__name__)
    @tick.before_loop
    async def before_tick(self):await self.wait_until_ready()
    def add_commands(self):
        group=self.group
        admin=app_commands.check(self.check_admin)
        @group.command(name="enter",description="Publish the Kotobuki entrance button")
        @admin
        async def enter(i: discord.Interaction):
            await i.response.send_message(
                content=(
                    "**Enter our shared universe.**\n"
                    "↗ For the full experience, select the pop-out "
                    "icon in the bottom-right corner after entering."
                ),
                view=self.portal(),
                ephemeral=False
            )
        @group.command(name="setup",description="Post the single permanent announcement in an existing channel")
        @admin
        async def setup(i:discord.Interaction,channel:discord.TextChannel):
            await i.response.defer(ephemeral=True,thinking=True)
            async with self.lock:
                s=await asyncio.to_thread(self.store.settings)
                if s.get("message_id"):
                    try:
                        message=await self.message(s)
                        await i.followup.send(f"Announcement already exists: {message.jump_url}. Use /kotobuki refresh.",ephemeral=True)
                    except (discord.NotFound,RuntimeError):
                        await i.followup.send("Stored announcement is unavailable. Use /kotobuki recover after confirming deletion.",ephemeral=True)
                    return
                if s.get("setup_pending"):
                    await i.followup.send("A prior setup outcome is uncertain. Check the original channel and use /kotobuki recover before retrying.",ephemeral=True);return
                p=channel.permissions_for(i.guild.me)
                if not all((p.view_channel,p.send_messages,p.embed_links,p.attach_files,p.read_message_history)):
                    await i.followup.send("Bot needs View Channel, Send Messages, Embed Links, Attach Files and Read Message History.",ephemeral=True);return
                await self.refresh_members()
                embed,file,_,_=await self.payload()
                await asyncio.to_thread(self.store.settings_set,setup_pending=channel.id)
                msg=await channel.send(embed=embed,file=file,view=self.portal(),allowed_mentions=NO_MENTIONS)
                await asyncio.to_thread(self.store.settings_set,channel_id=channel.id,message_id=msg.id,state="idle",setup_pending="")
            await i.followup.send(f"Kotobuki is ready: {msg.jump_url}. Scheduling remains idle until /kotobuki start.",ephemeral=True)
        @group.command(name="preview",description="Privately preview an announcement without publishing it")
        @admin
        @app_commands.choices(phase=[app_commands.Choice(name="The Gathering",value="gathering"),app_commands.Choice(name="New Year’s Day",value="living")])
        async def preview(i:discord.Interaction,phase:str="gathering"):
            await i.response.defer(ephemeral=True,thinking=True)
            embed,file,_,_=await self.payload(phase,True)
            await i.followup.send(embed=embed,file=file,view=self.portal(),ephemeral=True,allowed_mentions=NO_MENTIONS)
        @group.command(name="refresh",description="Update the existing announcement now")
        @admin
        async def refresh(i:discord.Interaction):
            await i.response.defer(ephemeral=True,thinking=True)
            async with self.lock:msg=await self.refresh()
            await i.followup.send(f"Updated {msg.jump_url}. No notification sent.",ephemeral=True)
        @group.command(name="sync",description="Refresh the eligible guild member directory")
        @admin
        async def sync(i:discord.Interaction):
            await i.response.defer(ephemeral=True,thinking=True)
            async with self.lock:count=await self.refresh_members()
            await i.followup.send(f"Synced {count:,} member stars.",ephemeral=True)
        async def transition(i,action):
            await i.response.defer(ephemeral=True,thinking=True)
            async with self.lock:
                s=await asyncio.to_thread(self.store.settings);state=s.get("state","idle")
                allowed={"start":("idle",),"resume":("paused",),"pause":("running",),"stop":("idle","paused","running")}
                if state not in allowed[action]:
                    await i.followup.send(f"Cannot {action} from {state}.",ephemeral=True);return
                if action in ("start","resume"):await self.message(s)
                target={"start":"running","resume":"running","pause":"paused","stop":"stopped"}[action]
                await asyncio.to_thread(self.store.settings_set,state=target)
            await i.followup.send(f"Kotobuki scheduling is now **{target}**.",ephemeral=True)
        @group.command(name="start",description="Activate scheduled announcement updates")
        @admin
        async def start(i:discord.Interaction):await transition(i,"start")
        @group.command(name="pause",description="Pause scheduled updates")
        @admin
        async def pause(i:discord.Interaction):await transition(i,"pause")
        @group.command(name="resume",description="Resume scheduled updates")
        @admin
        async def resume(i:discord.Interaction):await transition(i,"resume")
        @group.command(name="stop",description="Stop scheduled updates")
        @admin
        async def stop(i:discord.Interaction):await transition(i,"stop")
        @group.command(name="status",description="Private campaign status")
        @admin
        async def status(i:discord.Interaction):
            await i.response.defer(ephemeral=True,thinking=True)
            s=await asyncio.to_thread(self.store.settings);stats=await asyncio.to_thread(self.store.stats)
            lines="\n".join(f"{k.title()}: {v:,}" for k,v in stats.items())
            await i.followup.send(f"**{s.get('state')}** · {self.config.phase()}\n{lines}\nLast update: {s.get('last_day','never')}\nTimezone: {self.config.timezone}",ephemeral=True,allowed_mentions=NO_MENTIONS)
        @group.command(name="recover",description="Clear only the reference to a confirmed deleted announcement")
        @admin
        async def recover(i:discord.Interaction,confirm_deleted:bool=False):
            await i.response.defer(ephemeral=True,thinking=True)
            if not confirm_deleted:
                await i.followup.send("Set confirm_deleted to true only after verifying the original message was deleted.",ephemeral=True);return
            async with self.lock:
                s=await asyncio.to_thread(self.store.settings)
                if s.get("state")=="running":
                    await i.followup.send("Pause first.",ephemeral=True);return
                if not s.get("message_id"):
                    pending=s.get("setup_pending")
                    if pending:
                        channel=i.guild.get_channel(int(pending))
                        if channel is None:
                            await i.followup.send("Pending channel unavailable; check access before recovery.",ephemeral=True);return
                        async for message in channel.history(limit=100):
                            if message.author.id==self.user.id and any(e.footer.text=="KOTOBUKI · THE SKY WE SHARE · BLACK PYTHON DEVS" for e in message.embeds):
                                await asyncio.to_thread(self.store.settings_set,channel_id=channel.id,message_id=message.id,setup_pending="",state="idle")
                                await i.followup.send(f"Recovered original announcement: {message.jump_url}.",ephemeral=True);return
                        await asyncio.to_thread(self.store.settings_set,setup_pending="")
                        await i.followup.send("No recent announcement found; cleared reservation based on your confirmation. Re-run setup only if none exists.",ephemeral=True);return
                    await i.followup.send("No announcement reference to recover.",ephemeral=True);return
                try:await self.message(s)
                except discord.NotFound:
                    await asyncio.to_thread(self.store.settings_set,channel_id="",message_id="",state="idle",last_day="",last_phase="")
                    await i.followup.send("Removed missing announcement reference. Re-run /kotobuki setup.",ephemeral=True);return
                await i.followup.send("The original announcement still exists; nothing changed.",ephemeral=True)
