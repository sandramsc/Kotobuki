"""Run website and Discord bot together. Demo skips the Discord connection."""
import asyncio
from dataclasses import replace
import os
import logging
import uvicorn
from .api import create_app
from .config import Config
from .store import Store

async def main():
    cfg=Config.from_env()
    # Demo has its own database and cannot modify actual guild state.
    path=cfg.database.with_name(cfg.database.stem+"-demo.db") if cfg.demo else cfg.database
    rehearsal = os.getenv("KOTOBUKI_REHEARSAL", "0") == "1"
    if rehearsal:
        if cfg.demo or not cfg.activity or cfg.test_open or not cfg.admins:
            raise RuntimeError("Rehearsal needs the normal live guild configuration, TEST_OPEN=0 and ADMIN_IDS.")
        testers = frozenset(int(x.strip()) for x in os.getenv("KOTOBUKI_REHEARSAL_TESTERS", "").split(",") if x.strip())
        path = cfg.database.with_name(cfg.database.stem + "-rehearsal.db")
        cfg = replace(cfg, database=path, test_open=True, rehearsal=True,
                      rehearsal_users=cfg.admins | testers)
        logging.getLogger(__name__).warning("REHEARSAL ONLY: using %s. Live countdown temporarily paused.", path)
    elif cfg.test_open:
        import httpx
        async with httpx.AsyncClient(timeout=15) as client:
            result=await client.get(f"https://discord.com/api/v10/guilds/{cfg.guild_id}",params={"with_counts":"true"},headers={"Authorization":"Bot "+cfg.token})
            result.raise_for_status()
            count=result.json().get("approximate_member_count")
            if not isinstance(count,int) or count>=25:raise RuntimeError("Early unlock is restricted to a private test guild with fewer than 25 members.")
        path=cfg.database.with_name(cfg.database.stem+"-test.db")
    store=Store(path,"demo" if cfg.demo else cfg.guild_id, "kotobuki-demo-v2" if cfg.demo else cfg.secret)
    await asyncio.to_thread(store.initialize)
    server=uvicorn.Server(uvicorn.Config(create_app(cfg,store),host=cfg.host,port=cfg.port,access_log=False))
    if cfg.demo:
        await server.serve()
        return
    from .bot import KotobukiBot
    bot=KotobukiBot(cfg,store)
    tasks=[asyncio.create_task(server.serve()),asyncio.create_task(bot.start(cfg.token))]
    try:
        done,_=await asyncio.wait(tasks,return_when=asyncio.FIRST_COMPLETED)
        for t in done:
            if not t.cancelled() and t.exception():raise t.exception()
    finally:
        server.should_exit=True
        await bot.close()
        await asyncio.gather(*tasks,return_exceptions=True)

if __name__=="__main__":
    logging.basicConfig(level=logging.INFO,format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    asyncio.run(main())
