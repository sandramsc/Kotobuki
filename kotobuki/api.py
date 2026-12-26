"""Same-origin website and Discord OAuth2 API. Keep the bot token entirely server-side."""
from contextlib import asynccontextmanager
import asyncio
import hmac
import json
import re
import secrets
import time
from typing import Optional
from pathlib import Path
from urllib.parse import urlencode

import httpx
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, RedirectResponse, Response, JSONResponse
from pydantic import BaseModel
from .config import Config
from .store import Store, StoreError
from . import converse

WEB = Path(__file__).parent / "web"
DISCORD = "https://discord.com/api/v10"
SESSION = "kotobuki_session"
OAUTH = "kotobuki_oauth"

class ActivityExchange(BaseModel):
    code: str
    state: str

class Action(BaseModel):
    action: str
    target: Optional[str] = None
    enabled: Optional[bool] = None
    nonce: Optional[str] = None

def create_app(cfg: Config, store: Store):
    @asynccontextmanager
    async def lifespan(app):
        await asyncio.to_thread(store.initialize)
        if cfg.demo:
            await asyncio.to_thread(store.seed_demo)
        yield

    app = FastAPI(title="Kotobuki", docs_url=None, redoc_url=None, openapi_url=None, lifespan=lifespan)

    @app.middleware("http")
    async def headers(req, call_next):
        response = await call_next(req)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "no-referrer"
        # Activity pages may only be framed by Discord. Standalone mode keeps
        # the previous anti-framing policy.
        if not cfg.activity:
            response.headers["X-Frame-Options"] = "DENY"
        response.headers["Content-Security-Policy"] = "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data: https://cdn.discordapp.com; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self' https://discord.com; object-src 'none'"
        if cfg.activity:
            response.headers["Content-Security-Policy"] = "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self'; frame-ancestors https://discord.com https://*.discord.com https://discordapp.com https://*.discordapp.com https://*.discordsays.com; base-uri 'none'; form-action 'self'; object-src 'none'"
        if req.url.path.startswith(("/api/", "/auth/")) or req.url.path in ("/", "/config.js"):
            response.headers["Cache-Control"] = "no-store"
        return response

    def protect_post(req: Request):
        # Same-origin AJAX only. No CORS headers; custom header makes cross-origin
        # form requests impossible, and an exact Origin check guards browser writes.
        if req.headers.get("X-Kotobuki-Request") != "1" or req.headers.get("origin") != (cfg.activity_origin if cfg.activity and not cfg.demo else cfg.base_url):
            raise HTTPException(403,"Request origin invalid.")

    def require_open(req):
        # The server clock is the source of truth. Demo preview headers are
        # deliberately ignored in production.
        if cfg.phase()=="gathering" and not (cfg.demo and req.headers.get("X-Kotobuki-Preview")=="1"):
            raise HTTPException(423,"The stars are still gathering. Come back on January 1!")
    def session_token(req):
        if cfg.activity:
            value=req.headers.get("authorization", "")
            return value[7:] if value.startswith("Bearer ") else None
        return req.cookies.get(SESSION)
    async def member(req):
        if cfg.demo: return await asyncio.to_thread(store.demo_member)
        number=await asyncio.to_thread(store.session_member,session_token(req),cfg.rehearsal_users if cfg.rehearsal else None)
        if number is None: raise HTTPException(401,"Sign in with Discord.")
        return number

    converse_channel = converse.register(app,cfg,store,protect_post,require_open,member)

    @app.get("/")
    async def index(): return FileResponse(WEB/"index.html")
    @app.get("/style.css")
    async def style(): return FileResponse(WEB/"style.css",media_type="text/css")
    @app.get("/app.js")
    async def javascript(): return FileResponse(WEB/"app.js",media_type="application/javascript")

    # Kotobuki soundtrack (optional)
    @app.get("/music.js")
    async def soundtrack_script():
        return FileResponse(WEB / "music.js", media_type="application/javascript")

    @app.get("/sky-lofi.mp3")
    async def soundtrack_audio():
        return FileResponse(WEB / "sky-lofi.mp3", media_type="audio/mpeg")

    @app.get("/activity.js")
    async def activity_js():return FileResponse(WEB/"activity.js",media_type="application/javascript")
    @app.get("/discord-sdk.js")
    async def discord_sdk():
        path=WEB/"generated"/"discord-sdk.js"
        if not path.is_file():raise HTTPException(404,"Build the Activity SDK with npm run build.")
        return FileResponse(path,media_type="application/javascript")
    @app.get("/logo.png")
    async def logo():
        path=Path(__file__).parent/"assets"/"logo.png"
        if not path.is_file():raise HTTPException(404,"No official logo configured.")
        return FileResponse(path,media_type="image/png")
    @app.get("/config.js")
    async def settings_js():
        # No secrets; configuration emitted by server. The standalone static
        # version explicitly defaults to simulated demo mode.
        return Response("window.KOTOBUKI_CONFIG="+json.dumps({"demo":cfg.demo,"server":True,"converse_enabled":bool(converse_channel),"converse_notify_sender":converse.notify_sender_enabled(),"activity":cfg.activity,"client_id":cfg.client_id,"test_open":cfg.test_open,"timezone":str(cfg.timezone),"server_now":int(time.time()*1000),
                        "target":int(cfg.target.timestamp()*1000),"end":int(cfg.end.timestamp()*1000)})+";",
                        media_type="application/javascript")
    @app.get("/api/config")
    async def public_config():
        return {"demo":cfg.demo,"server":True,"activity":cfg.activity,"client_id":cfg.client_id,"test_open":cfg.test_open,"timezone":str(cfg.timezone),"server_now":int(time.time()*1000),"target":int(cfg.target.timestamp()*1000),"end":int(cfg.end.timestamp()*1000),
                "phase":cfg.phase(),"stats":await asyncio.to_thread(store.stats)}

    @app.get("/auth/discord")
    async def auth_start():
        if cfg.demo or cfg.activity: raise HTTPException(404,"Browser sign-in unavailable in Activity mode.")
        if cfg.phase()=="gathering":return RedirectResponse("/",status_code=303)
        state=secrets.token_urlsafe(32)
        await asyncio.to_thread(store.create_oauth_state,state)
        url="https://discord.com/oauth2/authorize?"+urlencode({"client_id":cfg.client_id,"response_type":"code","redirect_uri":cfg.callback,
            "scope":"identify guilds.members.read","state":state})
        response=RedirectResponse(url,status_code=303)
        response.set_cookie(OAUTH,state,httponly=True,secure=cfg.secure,samesite="lax",max_age=600,path="/auth/discord/callback")
        return response

    @app.get("/auth/discord/callback")
    async def auth_callback(req: Request, code: Optional[str]=None, state: Optional[str]=None, error: Optional[str]=None):
        def fail(reason):
            r=RedirectResponse("/?auth_error="+reason,status_code=303)
            r.delete_cookie(OAUTH,path="/auth/discord/callback")
            return r
        if cfg.demo or cfg.activity:return fail("demo")
        if cfg.phase()=="gathering":return fail("locked")
        cookie=req.cookies.get(OAUTH, "")
        if error or not code or not state or not cookie or not hmac.compare_digest(state,cookie):
            return fail("cancelled")
        if not await asyncio.to_thread(store.consume_oauth_state,state):return fail("expired")
        try:
            async with httpx.AsyncClient(timeout=15) as client:
                token=await client.post(DISCORD+"/oauth2/token",data={"client_id":cfg.client_id,"client_secret":cfg.client_secret,
                            "grant_type":"authorization_code","code":code,"redirect_uri":cfg.callback})
                token.raise_for_status()
                headers={"Authorization":"Bearer "+token.json()["access_token"]}
                user=await client.get(DISCORD+"/users/@me",headers=headers)
                guild_member=await client.get(DISCORD+f"/users/@me/guilds/{cfg.guild_id}/member",headers=headers)
                if guild_member.status_code in (403,404):return fail("not_member")
                user.raise_for_status();guild_member.raise_for_status()
                u,m=user.json(),guild_member.json()
                if u.get("bot") or m.get("pending"):return fail("not_member")
                uid=str(u["id"])
                if not uid.isdigit():return fail("discord")
                name=m.get("nick") or u.get("global_name") or u.get("username") or "BPD member"
                handle="@"+str(u.get("username","member"))
                avatar_hash=u.get("avatar")
                avatar=None
                if isinstance(avatar_hash,str) and re.fullmatch(r"(?:a_)?[a-fA-F0-9]{32}",avatar_hash):
                    avatar=f"https://cdn.discordapp.com/avatars/{uid}/{avatar_hash}.png?size=128"
        except (httpx.HTTPError,ValueError,TypeError,KeyError):
            return fail("discord")
        number=await asyncio.to_thread(store.login_member,uid,str(name),handle,avatar)
        prior=req.cookies.get(SESSION)
        if prior:await asyncio.to_thread(store.revoke_session,prior)
        session=secrets.token_urlsafe(48)
        await asyncio.to_thread(store.create_session,session,number)
        response=RedirectResponse("/",status_code=303)
        response.set_cookie(SESSION,session,httponly=True,secure=cfg.secure,samesite="lax",max_age=86400,path="/")
        response.delete_cookie(OAUTH,path="/auth/discord/callback")
        return response

    @app.post("/api/activity/start")
    async def activity_start(req: Request):
        if not cfg.activity or cfg.demo:raise HTTPException(404)
        protect_post(req)
        require_open(req)
        state=secrets.token_urlsafe(32)
        await asyncio.to_thread(store.create_oauth_state,state)
        return {"state":state}

    @app.post("/api/activity/exchange")
    async def activity_exchange(req: Request, body: ActivityExchange):
        if not cfg.activity or cfg.demo:raise HTTPException(404)
        protect_post(req)
        require_open(req)
        if not 1<=len(body.code)<=512 or not 1<=len(body.state)<=128:
            raise HTTPException(400,"Invalid authorization.")
        if not await asyncio.to_thread(store.consume_oauth_state,body.state):
            raise HTTPException(400,"Authorization expired; try again.")
        # The SDK code is exchanged server-side; never trust a user ID
        # submitted by the browser or retain Discord access tokens in SQLite.
        try:
            async with httpx.AsyncClient(timeout=15) as client:
                token=await client.post(DISCORD+"/oauth2/token",data={
                    "client_id":cfg.client_id,"client_secret":cfg.client_secret,
                    "grant_type":"authorization_code","code":body.code})
                token.raise_for_status()
                access=token.json()["access_token"]
                headers={"Authorization":"Bearer "+access}
                user=await client.get(DISCORD+"/users/@me",headers=headers)
                guild_member=await client.get(DISCORD+f"/users/@me/guilds/{cfg.guild_id}/member",headers=headers)
                if guild_member.status_code in (403,404):
                    raise HTTPException(403,"This Activity is for members of the configured community.")
                user.raise_for_status();guild_member.raise_for_status()
                u,m=user.json(),guild_member.json()
                uid=str(u["id"])
                if not uid.isdigit() or u.get("bot") or m.get("pending"):
                    raise HTTPException(403,"Community membership required.")
                if cfg.rehearsal and int(uid) not in cfg.rehearsal_users:
                    raise HTTPException(403,"Private rehearsal. Please come back for the campaign.")
                name=m.get("nick") or u.get("global_name") or u.get("username") or "BPD member"
                handle="@"+str(u.get("username","member"))
                avatar_hash=u.get("avatar")
                guild_hash=m.get("avatar")
                valid=lambda h:isinstance(h,str) and re.fullmatch(r"(?:a_)?[a-fA-F0-9]{32}",h)
                if valid(guild_hash):
                    avatar=f"https://cdn.discordapp.com/guilds/{cfg.guild_id}/users/{uid}/avatars/{guild_hash}.png?size=128"
                elif valid(avatar_hash):
                    avatar=f"https://cdn.discordapp.com/avatars/{uid}/{avatar_hash}.png?size=128"
                else:
                    disc=str(u.get("discriminator","0"))
                    index=int(disc)%5 if disc.isdigit() and disc!="0" else (int(uid)>>22)%6
                    avatar=f"https://cdn.discordapp.com/embed/avatars/{index}.png"
        except (httpx.HTTPError,ValueError,TypeError,KeyError):
            raise HTTPException(502,"Discord could not verify your account.")
        number=await asyncio.to_thread(store.login_member,uid,str(name),handle,avatar)
        session=secrets.token_urlsafe(48)
        await asyncio.to_thread(store.create_session,session,number,3600)
        return {"access_token":access,"session":session}

    @app.get("/api/sky")
    async def sky(req: Request):
        require_open(req)
        mid=await member(req)
        try:return await asyncio.to_thread(store.sky,mid)
        except StoreError:raise HTTPException(401,"Sign in with Discord.")

    @app.post("/api/action")
    async def action(req: Request, body: Action):
        protect_post(req)
        require_open(req)
        mid=await member(req)
        try:
            if body.action=="demo_wave_back":
                if not cfg.demo:raise HTTPException(400,"Unknown action.")
                return await asyncio.to_thread(store.simulate_wave_back,mid,body.target)
            return await asyncio.to_thread(store.action,mid,body.action,body.target,body.enabled,body.nonce)
        except StoreError as exc:raise HTTPException(400,str(exc))

    @app.post("/api/logout")
    async def logout(req: Request):
        protect_post(req)
        await asyncio.to_thread(store.revoke_session,session_token(req))
        r=JSONResponse({"ok":True})
        r.delete_cookie(SESSION,path="/")
        return r
    return app
