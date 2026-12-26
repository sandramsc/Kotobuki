"""Verify the Discord adapter registers its commands when discord.py is installed."""
import importlib.util
import tempfile
import unittest
from pathlib import Path
from zoneinfo import ZoneInfo
from kotobuki.config import Config
from kotobuki.store import Store

@unittest.skipUnless(importlib.util.find_spec("discord"),"discord.py not installed in this environment")
class BotRegistrationTests(unittest.IsolatedAsyncioTestCase):
    async def test_commands(self):
        from kotobuki.bot import KotobukiBot, Portal
        with tempfile.TemporaryDirectory() as tmp:
            cfg=Config(False,"https://kotobuki.test","127.0.0.1",8000,Path(tmp)/"data.db",ZoneInfo("Europe/Berlin"),"12345","test","1234","test",frozenset(),"only-test-secret"*3,9)
            db=Store(cfg.database,cfg.guild_id,cfg.secret);db.initialize()
            bot=KotobukiBot(cfg,db)
            try:
                names={c.name for c in bot.group.commands}
                self.assertTrue({"setup","preview","sync","refresh","start","pause","resume","stop","status","recover"}<=names)
                self.assertEqual(len(Portal(cfg.base_url).children),1)
            finally:await bot.close()
