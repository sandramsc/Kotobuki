"""One private shared conversation per mutual-wave pair; explicit public sharing."""
import os
import logging
import re
import secrets
import time

import asyncio
import httpx
from fastapi import HTTPException, Request
from pydantic import BaseModel

PROMPTS = tuple("""What's one small thing you'd love to make time for in 2027?
What would make this year feel like a good year for you?
What's something you're curious about learning just for fun?
What's one thing from 2026 you'd happily take into 2027?
What would you start this year if you didn't have to be good at it immediately?
What's one tiny habit that has made your days better?
What's a skill you'd enjoy learning together with another BPD member?
What would you like to celebrate by the end of January?
What's something you want to do more often this year?
What would you like to be pleasantly surprised by in 2027?
What's a project you've been keeping in the someday folder?
If your year had a theme song, what would it sound like?
What would a really satisfying weekend project look like to you?
If we had a BPD creative jam, what would you make?
What's an idea you wish existed as a useful little app?
If you could automate one harmless everyday annoyance, what would it be?
What would you build with a Raspberry Pi and a free afternoon?
What kind of project makes you lose track of time?
If you could build something together in 2027, what would it be?
What's a tiny project that could make someone else's day easier?
What would you create for a hackathon with the theme joy?
What's an open-source project you would love to explore?
If you could make a tool for your favourite hobby, what would it do?
What's the smallest app you've seen that was genuinely delightful?
What was the first thing you ever programmed?
What's a piece of technology you remember being excited about as a kid?
What was your first programming language?
What did you think coding would be like before you tried it?
What old game or website still holds a special place in your heart?
What's a tech trend you were completely wrong about?
What was your first successful debugging victory?
What's a small coding milestone that felt enormous at the time?
What was the first website you remember spending time on?
What's a skill you learned somewhere unexpected?
What was a memorable thing someone taught you when you were starting out?
What's something you used to find intimidating that now feels ordinary?
If your code could talk, what would it complain about?
What's the funniest harmless bug you've ever encountered?
What's a variable name you were unnecessarily proud of?
If Python had a mascot sidekick, what animal should it be?
What's your most harmless but controversial tech opinion?
What's your favourite wildly impractical feature idea?
What error message deserves an award for being unhelpful?
If your keyboard could give you a review, what would it say?
What's the most amusing name you've given a personal project?
What everyday task deserves its own absurdly overengineered solution?
What would your developer superhero power be?
If you could rename one programming concept, what would you call it?
What's a favourite comfort food you'd recommend to the community?
What song always puts you in a good mood?
What's a movie you wish you could watch for the first time again?
What book, comic or story has stayed with you?
What's an underrated show or podcast you'd recommend?
What's a game you never get tired of playing?
What's a hobby that has nothing to do with technology?
What could you talk about for hours with the right person?
What would we find you doing on a completely free Saturday?
What's an album you'd recommend to someone exploring new music?
What's something you collect, or would love to collect?
What's a creative thing you'd like to try with no expectation of being good at it?
What's a tradition you enjoy, whether old or newly invented?
What's a phrase or expression that always makes you smile?
What's a local dish you'd recommend to a visitor?
What's a place you think deserves more appreciation?
What's a celebration you'd love to experience somewhere new?
What's a good way to welcome someone who's new to your community?
What's a story, song or craft from your community that you'd recommend exploring?
What's a word in any language you love the sound of?
What little thing reminds you of home?
What's a favourite way to spend time with people you care about?
What's a piece of art from any culture that you find inspiring?
What's a tradition you'd love to invent for BPD?
What brought you to Black Python Devs?
What's one thing you'd enjoy seeing more of in BPD?
What would make it easier for a new member to join a conversation?
What kind of community event would you actually look forward to?
What's a topic you'd love to hear other members talk about?
What's a small way a developer community can be more welcoming?
What would make a virtual meetup feel less awkward?
What's a question you wish people asked each other more often?
What's an online community moment that made you feel included?
If we hosted a friendly no-pressure skill swap, what would you offer or learn?
What's something you'd love to discover about fellow BPD members?
How would you describe your ideal developer hangout?
What's a tool you wish someone had introduced you to sooner?
What's a Python feature you're glad you discovered?
What's something you learned recently that surprised you?
What's your favourite way to learn a new technical skill?
What's one programming concept that clicked after someone explained it differently?
What is a debugging technique you find especially useful?
What's an underrated resource for learning something new?
What's a small accessibility improvement you wish more apps included?
What makes documentation genuinely helpful to you?
What's a development habit you picked up from someone else?
What's something you'd like to teach a beginner in ten minutes?
What's a programming topic you'd like explained over a relaxed chat?
Would you rather have a week of perfect documentation or a week of perfectly readable code?
Tabs or spaces: can we agree on anything other than that it depends?
Would you rather work on a beautifully polished small tool or an ambitious rough prototype?
Which would you choose for a team project: a shared playlist or a shared snack budget?
Would you rather spend an afternoon making something or exploring something someone else made?
Which do you enjoy more: starting a project or finishing one?
Would you rather have a superpower that finds bugs or one that names things perfectly?
Which is more satisfying: deleting unnecessary code or getting a tricky test to pass?
Would you rather design a tiny game or a useful utility?
Which makes a better learning adventure: reading a book or building a little project?
Would you rather have unlimited stickers or unlimited notebooks?
What's your favourite harmless debate to have with friends?
If you could have a fictional creature as a desk companion, which one?
What's one everyday object that deserves a more dramatic name?
If you could turn any hobby into a friendly competition, what would it be?
What's the perfect soundtrack to a rainy afternoon?
If you had a spaceship, what would you name it?
If your personality were a weather forecast, what would today's forecast say?
What would you put in a community time capsule for 2037?
If you could invent a new holiday, what would it celebrate?
What would the title of a sitcom about developers in 2027 be?
If you had a constellation named after a hobby, what shape would it be?
What imaginary museum would you love to visit?
If you could bring one fictional gadget into everyday life, which would it be?
What's a small win from 2026 you're proud of?
What's something you learned about teamwork from a surprising experience?
What's a kind gesture you remember from someone in tech?
What's a small thing that reliably brightens your day?
What's a compliment about your work that meant a lot to you?
What's something you appreciate more now than you did five years ago?
What's a good reminder for someone who's learning something difficult?
What's an accomplishment that deserves more celebration than it usually gets?
What's something you do when you need a creative reset?
What's a piece of advice you would happily pass along?
What's a quality you appreciate in collaborators?
What's a memory of learning something that still makes you smile?
What's an invention you hope to see become ordinary in our lifetimes?
What's one thing technology could make less complicated?
What would a thoughtful digital space for developers look like?
What's a technology topic you want to understand better, without the hype?
How could we make learning to code more enjoyable for beginners?
What's an everyday problem you'd love to see open source solve?
If you could help design the perfect coding tutorial, what would it include?
What would you like to see more of in ethical and accessible technology?
What's a tiny feature that makes an app feel genuinely considerate?
Which overlooked problem deserves more creative attention?
What's a tool you think should be easier for everyone to use?
What's something you wish more developers built for fun rather than productivity?
What's something you can teach someone else that isn't on your CV?
What's a food combination you would defend with enthusiasm?
What's a low-cost activity that makes a great day out?
What's a skill you'd try if someone invited you to learn alongside them?
What's one thing that makes you laugh almost every time?
What's a favourite conversation topic that never gets boring?
What's your ideal way to spend a long train journey?
What is the best thing about your favourite season?
What's a small ritual that helps you settle into your day?
What's the most memorable recommendation you've received from a friend?
What's your favourite way to discover new music or stories?
What's something ordinary that you find unexpectedly beautiful?""".splitlines())
DISCORD = "https://discord.com/api/v10"
LOG = logging.getLogger(__name__)



class ConversationError(Exception):
    pass


def notify_sender_enabled():
    return os.getenv("KOTOBUKI_CONVERSE_NOTIFY_SENDER", "0") == "1"


def initialize(db):
    # Consent is per wave, not inferred from server membership or past waves.
    db.execute("""CREATE TABLE IF NOT EXISTS conversation_wave_consent (
        sender INTEGER NOT NULL,
        receiver INTEGER NOT NULL,
        notify INTEGER NOT NULL CHECK(notify IN (0,1)),
        PRIMARY KEY(sender,receiver),
        FOREIGN KEY(sender,receiver) REFERENCES waves(sender,receiver) ON DELETE CASCADE
    )""")
    db.execute("""CREATE TABLE IF NOT EXISTS conversation_starts (
        low INTEGER NOT NULL REFERENCES members(number),
        high INTEGER NOT NULL REFERENCES members(number),
        prompt TEXT NOT NULL,
        state TEXT NOT NULL DEFAULT 'ready'
            CHECK(state IN ('ready','reserved','posted','uncertain')),
        poster INTEGER REFERENCES members(number),
        reserved_at INTEGER,
        nonce TEXT,
        channel_id TEXT,
        message_id TEXT,
        PRIMARY KEY(low,high), CHECK(low<high)
    )""")
    db.execute("CREATE INDEX IF NOT EXISTS converse_high_idx ON conversation_starts(high)")
    db.execute("CREATE INDEX IF NOT EXISTS converse_poster_idx ON conversation_starts(poster,reserved_at)")
    db.execute("CREATE INDEX IF NOT EXISTS converse_channel_idx ON conversation_starts(channel_id,reserved_at)")
    # Clearing a wave (e.g. the existing campaign reset) clears its conversation.
    db.execute("""CREATE TRIGGER IF NOT EXISTS converse_wave_deleted
        AFTER DELETE ON waves BEGIN
          DELETE FROM conversation_starts
          WHERE low=min(OLD.sender,OLD.receiver) AND high=max(OLD.sender,OLD.receiver);
        END""")
    # Backfill existing reciprocal waves, without changing counters or posting.
    pairs = db.execute("""SELECT a.sender,a.receiver FROM waves a
        JOIN waves b ON a.sender=b.receiver AND a.receiver=b.sender
        LEFT JOIN conversation_starts c ON c.low=a.sender AND c.high=a.receiver
        WHERE a.sender<a.receiver AND c.low IS NULL""").fetchall()
    for low, high in pairs:
        db.execute("INSERT OR IGNORE INTO conversation_starts(low,high,prompt) VALUES (?,?,?)",
                   (low, high, secrets.choice(PROMPTS)))


def record_wave_consent(db, sender, receiver, notice):
    # A quiet consent never authorizes a ping, even if the campaign setting changes.
    if notice not in ("pair-share-v1", "pair-share-notify-v1"):
        return
    db.execute("""INSERT INTO conversation_wave_consent(sender,receiver,notify) VALUES (?,?,?)
        ON CONFLICT(sender,receiver) DO UPDATE SET notify=excluded.notify""",
        (sender, receiver, int(notice=="pair-share-notify-v1")))


def ensure(db, member, other):
    if member == other:
        return
    low, high = sorted((member, other))
    if db.execute("""SELECT 1 FROM waves a JOIN waves b
        ON a.sender=b.receiver AND a.receiver=b.sender
        WHERE a.sender=? AND a.receiver=?""", (low, high)).fetchone():
        db.execute("INSERT OR IGNORE INTO conversation_starts(low,high,prompt) VALUES (?,?,?)",
                   (low, high, secrets.choice(PROMPTS)))


def _public(row, guild):
    result = {"prompt": row["prompt"], "state": row["state"]}
    if row["state"] == "posted":
        result["message_url"] = f"https://discord.com/channels/{guild}/{row['channel_id']}/{row['message_id']}"
    return result


def next_wave(db, member):
    """Oldest visible received wave that has not led to a confirmed public post."""
    row = db.execute("""SELECT m.star_key FROM waves w
        JOIN members m ON m.number=w.sender AND m.active=1 AND m.discoverable=1
        LEFT JOIN conversation_starts c ON c.low=min(w.sender,w.receiver)
            AND c.high=max(w.sender,w.receiver)
        WHERE w.receiver=? AND (c.state IS NULL OR c.state!='posted')
        ORDER BY w.rowid LIMIT 1""", (member,)).fetchone()
    return row[0] if row else None


def view(db, member, guild):
    """Only return the signed-in member's currently discoverable reciprocal pairs."""
    rows = db.execute("""SELECT m.star_key, c.*, consent.notify AS partner_notify FROM conversation_starts c
        JOIN members own ON own.number=? AND own.active=1 AND own.discoverable=1
        JOIN members m ON m.number=CASE WHEN c.low=own.number THEN c.high ELSE c.low END
            AND m.active=1 AND m.discoverable=1
        JOIN waves a ON a.sender=own.number AND a.receiver=m.number
        JOIN waves b ON b.sender=m.number AND b.receiver=own.number
        LEFT JOIN conversation_wave_consent consent ON consent.sender=m.number AND consent.receiver=own.number
        WHERE own.number IN (c.low,c.high)""", (member,))
    # One unshared received wave at a time. Previously shared conversations
    # remain reachable from the corresponding member's star profile.
    pending = next_wave(db, member)
    result = {}
    for row in rows:
        if row["state"] != "posted" and row["star_key"] != pending:
            continue
        info = _public(row, guild)
        if row["state"] != "posted":
            info["partner_named"] = row["partner_notify"] is not None
            info["partner_notifiable"] = bool(row["partner_notify"])
        result[row["star_key"]] = info
    return result


def _pair(db, member, target):
    row = db.execute("""SELECT m.number FROM members m
        JOIN members own ON own.number=? AND own.active=1 AND own.discoverable=1
        JOIN waves a ON a.sender=own.number AND a.receiver=m.number
        JOIN waves b ON b.sender=m.number AND b.receiver=own.number
        WHERE m.star_key=? AND m.active=1 AND m.discoverable=1
        AND m.number!=own.number""", (member, target)).fetchone()
    if not row:
        raise ConversationError("Both stars must be visible and have waved at one another.")
    return tuple(sorted((member, row["number"])))


def claim(store, member, target, channel):
    """Reserve before delivery. Only a definitely rejected send can be retried."""
    with store.tx(True) as db:
        pair = _pair(db, member, target)
        ensure(db, *pair)
        row = db.execute("SELECT * FROM conversation_starts WHERE low=? AND high=?", pair).fetchone()
        if row["state"] == "posted":
            return pair, _public(row, store.guild), None
        if row["state"] != "ready":
            raise ConversationError("This question may already have been shared. Check the conversation channel; it will not be posted twice.")
        now = int(time.time())
        if next_wave(db, member) != target:
            raise ConversationError("You have another received wave waiting. Open that wave first, then the next will appear.")
        # Keep a popular launch from turning the text channel into a bot feed.
        if db.execute("""SELECT count(*) FROM conversation_starts WHERE channel_id=?
            AND reserved_at>? AND state IN ('reserved','posted','uncertain')""",
            (channel, now-60)).fetchone()[0] >= 6:
            raise ConversationError("The conversation channel is busy. Please try again in a minute.")
        nonce = secrets.token_hex(12)
        db.execute("""UPDATE conversation_starts SET state='reserved',poster=?,reserved_at=?,
            nonce=?,channel_id=?,message_id=NULL WHERE low=? AND high=?""",
            (member, now, nonce, channel, *pair))
        return pair, _public(row, store.guild), nonce


def finish(store, pair, nonce, state, message_id=None):
    if state not in ("ready", "posted", "uncertain"):
        raise ValueError("Invalid conversation delivery state")
    with store.tx(True) as db:
        if state == "ready":
            db.execute("""UPDATE conversation_starts SET state='ready',poster=NULL,reserved_at=NULL,
                nonce=NULL,channel_id=NULL,message_id=NULL
                WHERE low=? AND high=? AND nonce=? AND state='reserved'""", (*pair, nonce))
        else:
            db.execute("""UPDATE conversation_starts SET state=?,message_id=?
                WHERE low=? AND high=? AND nonce=? AND state='reserved'""",
                (state, message_id, *pair, nonce))
        row = db.execute("SELECT * FROM conversation_starts WHERE low=? AND high=?", pair).fetchone()
        return _public(row, store.guild)


def channel_from_env(cfg):
    # No public posting from demos. Rehearsal/test mode never uses production ID.
    if cfg.demo:
        return ""
    testing = getattr(cfg, "rehearsal", False) or cfg.test_open
    key = "KOTOBUKI_CONVERSE_TEST_CHANNEL_ID" if testing else "KOTOBUKI_CONVERSE_CHANNEL_ID"
    channel = os.getenv(key, "").strip()
    if channel and not re.fullmatch(r"[0-9]{1,20}", channel):
        raise ValueError(key + " must contain a Discord channel ID, not a channel name or link.")
    return channel


def _starter_discord_id(store, member):
    """Resolve the actual authenticated sharer, never a browser-supplied identity."""
    with store.tx() as db:
        row = db.execute(
            "SELECT discord_id FROM members WHERE number=? AND active=1 AND discoverable=1",
            (member,)).fetchone()
        uid = str(row[0]) if row else ""
        if not re.fullmatch(r"[0-9]{1,20}", uid):
            raise ConversationError("Your visible Discord identity could not be verified.")
        return uid


def _peer_attribution(store, member, target):
    """Only identify an active, visible partner whose own wave granted consent."""
    with store.tx() as db:
        row = db.execute("""SELECT m.discord_id, c.notify FROM members m
            JOIN conversation_wave_consent c ON c.sender=m.number AND c.receiver=?
            WHERE m.star_key=? AND m.active=1 AND m.discoverable=1""", (member,target)).fetchone()
        if row and re.fullmatch(r"[0-9]{1,20}", str(row["discord_id"])):
            return str(row["discord_id"]), bool(row["notify"])
        return None, False


class ShareRequest(BaseModel):
    target: str


def register(app, cfg, store, protect_post, require_open, member):
    channel = channel_from_env(cfg)

    @app.post("/api/converse")
    async def share(req: Request, body: ShareRequest):
        protect_post(req)
        require_open(req)
        mid = await member(req)
        if not channel or cfg.demo:
            raise HTTPException(503, "The conversation channel is not configured for this mode.")
        if not 1 <= len(body.target) <= 64:
            raise HTTPException(400, "Invalid star.")
        try:
            starter_id = await asyncio.to_thread(_starter_discord_id, store, mid)
            peer_id, peer_notify = await asyncio.to_thread(_peer_attribution, store, mid, body.target)
            pair, info, nonce = await asyncio.to_thread(claim, store, mid, body.target, channel)
        except ConversationError as exc:
            raise HTTPException(409, str(exc))
        if nonce is None:
            return info  # Already posted, same link for both members.
        # A question is addressed to the connected pair, not the entire server.
        # The partner is named only if their own wave supplied the sharing notice.
        testing = getattr(cfg, "rehearsal", False) or cfg.test_open
        prefix = "**REHEARSAL · test conversation**\n\n" if testing else ""
        if peer_id:
            content = (prefix + "✦ **Our stars aligned via Kotobuki!**\n\n"
                       f"<@{peer_id}> waved to <@{starter_id}>, who brought their connection to Discord.\n\n"
                       f"**{info['prompt']}**\n\n"
                       "Over to you two! ✧")
        else:
            # Legacy waves were sent before the public attribution notice existed.
            content = (prefix + "✦ **Our stars aligned via Kotobuki!**\n\n"
                       f"<@{starter_id}> brought a question from their connection:\n\n"
                       f"**{info['prompt']}**\n\n"
                       "Over to you and your fellow star! ✧")
        allowed_mentions = {"parse": []}
        if peer_id and peer_notify and notify_sender_enabled() and not testing:
            allowed_mentions["users"] = [peer_id]
        headers = {"Authorization": "Bot " + cfg.token}
        attempted = False
        stage = "channel lookup"
        try:
            async with httpx.AsyncClient(timeout=15) as client:
                # A misconfigured ID must never deliver into another guild or a DM.
                check = await client.get(DISCORD + f"/channels/{channel}", headers=headers)
                check.raise_for_status()
                dest = check.json()
                if (str(dest.get("guild_id")) != str(cfg.guild_id) or
                        dest.get("type") != 0 or str(dest.get("id")) != channel):
                    raise ValueError("Not a configured guild text channel.")
                stage = "message send"
                attempted = True
                sent = await client.post(DISCORD + f"/channels/{channel}/messages", headers=headers,
                    json={"content": content, "allowed_mentions": allowed_mentions,
                          "nonce": nonce, "enforce_nonce": True})
                if 400 <= sent.status_code < 500 and sent.status_code != 408:
                    # Definitive rejection. A member can retry after permissions are fixed.
                    attempted = False
                sent.raise_for_status()
                msg = sent.json()
                message_id = str(msg.get("id", ""))
                if not re.fullmatch(r"[0-9]{1,20}", message_id) or str(msg.get("channel_id")) != channel:
                    raise ValueError("Discord response did not confirm the message.")
        except (httpx.HTTPError, ValueError, TypeError, KeyError) as exc:
            await asyncio.to_thread(finish, store, pair, nonce, "uncertain" if attempted else "ready")
            status = None
            code = None
            if isinstance(exc, httpx.HTTPStatusError):
                status = exc.response.status_code
                try:
                    code = exc.response.json().get("code")
                    if not isinstance(code, int):
                        code = None
                except (ValueError, AttributeError):
                    pass
            LOG.warning("Conversation %s failed: %s; Discord HTTP=%s code=%s; delivery=%s",
                        stage, type(exc).__name__, status, code,
                        "uncertain" if attempted else "not sent")
            if attempted:
                detail = "The send could not be confirmed. Check the conversation channel; Kotobuki will not retry automatically."
            elif status == 403:
                detail = "Discord denied access. Give Kotobuki View Channel and Send Messages permission in the configured conversation channel."
            elif status == 404:
                detail = "Discord could not find the configured conversation channel. Check the channel ID and Kotobuki's access."
            elif status == 429:
                detail = "Discord is limiting message sends. Please wait a minute and try again."
            elif status:
                detail = f"Discord rejected the conversation request (HTTP {status}, code {code or 'unknown'}). Check the local server log."
            else:
                detail = "Kotobuki could not verify the conversation channel. Check its ID, server and bot permissions; see the local log."
            # An application-level failed dependency is not a gateway failure.
            # A 4xx JSON response avoids proxy-generated HTML replacing the explanation.
            raise HTTPException(424, detail) from exc
        return await asyncio.to_thread(finish, store, pair, nonce, "posted", message_id)

    return channel
