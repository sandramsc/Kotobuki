"""Network-free tests of the mutual-wave to Discord conversation handoff."""
import os
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch
from zoneinfo import ZoneInfo
import httpx
from fastapi.testclient import TestClient
from kotobuki.config import Config
from kotobuki.store import Store
from kotobuki.api import create_app
from kotobuki import converse


class FakeDiscord:
    def __init__(self, *, guild="123", status=200, timeout=False):
        self.guild, self.status, self.timeout = guild, status, timeout
        self.posts = []

    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        pass

    async def get(self, url, **kwargs):
        return httpx.Response(200, json={"id": url.split("/")[-1], "guild_id": self.guild, "type": 0},
                              request=httpx.Request("GET", url))

    async def post(self, url, **kwargs):
        self.posts.append((url, kwargs["json"]))
        if self.timeout:
            raise httpx.ReadTimeout("mock timeout")
        return httpx.Response(self.status, json={"id": "9001", "channel_id": url.split("/")[-2]},
                              request=httpx.Request("POST", url))


class ConverseTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        path = Path(self.temp.name) / "test.db"
        self.cfg = Config(False, "https://kotobuki.test", "127.0.0.1", 8000, path,
                          ZoneInfo("Europe/Berlin"), "123", "testtoken", "1234", "testsecret",
                          frozenset(), "unit-test-secret"*3, 9)
        self.store = Store(path, "123", self.cfg.secret)
        self.store.initialize()
        self.store.sync_members(["1", "2", "3"])
        self.a, self.b, self.c = [self.store.login_member(str(i), name, "@"+name, None)
                                 for i, name in enumerate(("Amara", "Kwame", "Zuri"), 1)]
        for m in (self.a, self.b, self.c):
            self.store.action(m, "visibility", enabled=True)
        self.ak, self.bk, self.ck = [self.store.sky(m)["me"] for m in (self.a, self.b, self.c)]
        for m, token in zip((self.a, self.b, self.c), ("a", "b", "c")):
            self.store.create_session(token, m)
        self.headers = {"Origin": self.cfg.base_url, "X-Kotobuki-Request": "1"}
        self.env = patch.dict(os.environ, {"KOTOBUKI_CONVERSE_CHANNEL_ID": "456",
                                           "KOTOBUKI_CONVERSE_TEST_CHANNEL_ID": "789"})
        self.env.start()
        self.addCleanup(self.env.stop)

    def mutual(self):
        self.store.action(self.a, "wave", self.bk)
        self.assertEqual(self.store.sky(self.a)["conversations"], {})
        self.store.action(self.b, "wave", self.ak)
        return self.store.sky(self.a)["conversations"][self.bk]

    def test_bank_shared_prompt_and_persistence(self):
        self.assertGreaterEqual(len(converse.PROMPTS), 150)
        self.assertEqual(len(set(converse.PROMPTS)), len(converse.PROMPTS))
        self.assertTrue(all(p.endswith("?") for p in converse.PROMPTS))
        info = self.mutual()
        self.assertIn(info["prompt"], converse.PROMPTS)
        self.assertEqual(info, self.store.sky(self.b)["conversations"][self.ak])
        self.assertEqual(self.store.sky(self.c)["conversations"], {})
        self.store.action(self.b, "wave", self.ak)
        restarted = Store(self.cfg.database, "123", self.cfg.secret)
        restarted.initialize()
        self.assertEqual(info, restarted.sky(self.a)["conversations"][self.bk])
        self.assertEqual(restarted.stats()["connections"], 1)
        restarted.action(self.b, "visibility", enabled=False)
        self.assertEqual(restarted.sky(self.a)["conversations"], {})
        self.assertEqual(restarted.sky(self.b)["conversations"], {})
        with self.assertRaises(converse.ConversationError):
            converse.claim(restarted, self.a, self.bk, "456")

    def test_backfill_and_reset(self):
        with self.store.tx(True) as db:
            db.execute("INSERT INTO waves VALUES (?,?)", (self.a,self.b))
            db.execute("INSERT INTO waves VALUES (?,?)", (self.b,self.a))
        self.store.initialize()
        self.assertIn(self.bk, self.store.sky(self.a)["conversations"])
        with self.store.tx(True) as db:
            db.execute("DELETE FROM waves")
            self.assertEqual(db.execute("SELECT count(*) FROM conversation_starts").fetchone()[0],0)
        self.assertEqual(self.store.sky(self.a)["conversations"], {})

    def test_rehearsal_channel_is_separate(self):
        self.assertEqual(converse.channel_from_env(self.cfg), "456")
        self.assertEqual(converse.channel_from_env(replace(self.cfg,test_open=True)), "789")
        with patch.dict(os.environ, {"KOTOBUKI_CONVERSE_TEST_CHANNEL_ID": ""}):
            self.assertEqual(converse.channel_from_env(replace(self.cfg,test_open=True)), "")
        self.assertEqual(converse.channel_from_env(replace(self.cfg,demo=True)), "")

    def test_concurrent_reservations(self):
        self.mutual()
        def reserve(args):
            try:
                return converse.claim(self.store,*args,"456")
            except converse.ConversationError:
                return None
        with ThreadPoolExecutor(max_workers=8) as pool:
            result = list(pool.map(reserve, [(self.a,self.bk),(self.b,self.ak)]*4))
        self.assertEqual(sum(r is not None for r in result),1)

    def test_fifo_one_wave_then_next_after_confirmed_post(self):
        self.mutual()
        self.store.action(self.a,"wave",self.ck)
        self.store.action(self.c,"wave",self.ak)
        result=self.store.sky(self.a)
        self.assertEqual(result["next_wave"],self.bk)
        self.assertIn(self.bk,result["conversations"])
        self.assertNotIn(self.ck,result["conversations"])
        self.assertEqual(result["my_stats"]["waves_received"],2)
        with self.assertRaises(converse.ConversationError):
            converse.claim(self.store,self.a,self.ck,"456")
        pair,info,nonce=converse.claim(self.store,self.a,self.bk,"456")
        # A failed send must not consume the active wave.
        converse.finish(self.store,pair,nonce,"ready")
        self.assertEqual(self.store.sky(self.a)["next_wave"],self.bk)
        pair,info,nonce=converse.claim(self.store,self.a,self.bk,"456")
        posted=converse.finish(self.store,pair,nonce,"posted","9001")
        self.assertEqual(self.store.sky(self.b)["conversations"][self.ak],posted)
        self.assertIsNone(self.store.sky(self.b)["next_wave"])
        result=self.store.sky(self.a)
        self.assertEqual(result["next_wave"],self.ck)
        self.assertIn(self.ck,result["conversations"])
        self.assertEqual(result["my_stats"]["waves_received"],2)
        second,info,nonce=converse.claim(self.store,self.a,self.ck,"456")
        converse.finish(self.store,second,nonce,"posted","9002")
        self.assertIsNone(self.store.sky(self.a)["next_wave"])
        self.assertEqual(self.store.stats()["connections"],2)

    @patch.object(Config, "phase", return_value="living")
    def test_authorized_one_post_both_members_and_no_mentions(self, _phase):
        info = self.mutual()
        discord = FakeDiscord()
        with TestClient(create_app(self.cfg,self.store), base_url=self.cfg.base_url) as client:
            with patch("kotobuki.converse.httpx.AsyncClient", return_value=discord):
                def share(key, headers=self.headers):
                    return client.post("/api/converse",headers=headers,json={"target":key})
                self.assertEqual(share(self.bk).status_code,401)
                client.cookies.set("kotobuki_session","c")
                self.assertEqual(share(self.bk).status_code,409)
                client.cookies.set("kotobuki_session","a")
                self.assertEqual(share(self.bk,{}).status_code,403)
                self.assertEqual(share(self.ck).status_code,409)
                self.assertEqual(discord.posts,[])
                sent = share(self.bk)
                self.assertEqual(sent.status_code,200,sent.text)
                data = sent.json()
                self.assertEqual(data["prompt"],info["prompt"])
                self.assertEqual(data["message_url"],"https://discord.com/channels/123/456/9001")
                client.cookies.set("kotobuki_session","b")
                self.assertEqual(share(self.ak).json(),data)
                self.assertEqual(len(discord.posts),1)
                url, payload = discord.posts[0]
                self.assertEqual(url,"https://discord.com/api/v10/channels/456/messages")
                self.assertIn(info["prompt"],payload["content"])
                self.assertIn("<@1>",payload["content"])
                self.assertNotIn("<@2>",payload["content"])
                self.assertNotIn("Kwame",payload["content"])
                self.assertEqual(payload["allowed_mentions"],{"parse":[]})
                self.assertTrue(payload["enforce_nonce"])
                self.assertEqual(client.get("/api/sky").json()["conversations"][self.ak],data)
        restarted=Store(self.cfg.database,"123",self.cfg.secret)
        restarted.initialize()
        self.assertEqual(restarted.sky(self.a)["conversations"][self.bk],data)

    @patch.object(Config, "phase", return_value="living")
    def test_attribution_uses_session_not_browser_or_first_wave(self, _phase):
        self.mutual()
        discord = FakeDiscord()
        with TestClient(create_app(self.cfg,self.store), base_url=self.cfg.base_url) as client:
            client.cookies.set("kotobuki_session","b")
            with patch("kotobuki.converse.httpx.AsyncClient",return_value=discord):
                response=client.post("/api/converse",headers=self.headers,
                    json={"target":self.ak,"starter_id":"1"})
                self.assertEqual(response.status_code,200,response.text)
                self.assertEqual(len(discord.posts),1)
                payload=discord.posts[0][1]
                self.assertIn("<@2>",payload["content"])
                self.assertNotIn("<@1>",payload["content"])
                self.assertEqual(payload["allowed_mentions"],{"parse":[]})
                self.assertNotIn("starter_id",response.json())

    @patch.object(Config, "phase", return_value="living")
    def test_pair_attribution_and_only_consented_partner_ping(self,_phase):
        # The sender opts into one notification when sending the wave.
        self.store.action(self.a,"wave",self.bk,nonce="pair-share-notify-v1")
        self.store.action(self.b,"wave",self.ak,nonce="pair-share-v1")
        info=self.store.sky(self.b)["conversations"][self.ak]
        self.assertTrue(info["partner_named"])
        self.assertTrue(info["partner_notifiable"])
        self.assertFalse(self.store.sky(self.a)["conversations"][self.bk]["partner_notifiable"])
        discord=FakeDiscord()
        with patch.dict(os.environ,{"KOTOBUKI_CONVERSE_NOTIFY_SENDER":"1"}):
            with TestClient(create_app(self.cfg,self.store),base_url=self.cfg.base_url) as client:
                client.cookies.set("kotobuki_session","b")
                with patch("kotobuki.converse.httpx.AsyncClient",return_value=discord):
                    result=client.post("/api/converse",headers=self.headers,json={"target":self.ak})
                    self.assertEqual(result.status_code,200,result.text)
                    self.assertIn("<@1> waved to <@2>",discord.posts[0][1]["content"])
                    self.assertEqual(discord.posts[0][1]["allowed_mentions"],{"parse":[],"users":["1"]})
                    client.cookies.set("kotobuki_session","a")
                    repeat=client.post("/api/converse",headers=self.headers,json={"target":self.bk})
                    self.assertEqual(repeat.json(),result.json())
                    self.assertEqual(len(discord.posts),1)

    @patch.object(Config, "phase", return_value="living")
    def test_quiet_consent_never_pings_even_if_enabled_later(self,_phase):
        self.store.action(self.a,"wave",self.bk,nonce="pair-share-v1")
        self.store.action(self.b,"wave",self.ak,nonce="pair-share-v1")
        discord=FakeDiscord()
        with patch.dict(os.environ,{"KOTOBUKI_CONVERSE_NOTIFY_SENDER":"1"}):
            with TestClient(create_app(self.cfg,self.store),base_url=self.cfg.base_url) as client:
                client.cookies.set("kotobuki_session","b")
                with patch("kotobuki.converse.httpx.AsyncClient",return_value=discord):
                    result=client.post("/api/converse",headers=self.headers,json={"target":self.ak})
                    self.assertEqual(result.status_code,200,result.text)
                    self.assertIn("<@1> waved to <@2>",discord.posts[0][1]["content"])
                    self.assertEqual(discord.posts[0][1]["allowed_mentions"],{"parse":[]})

    @patch.object(Config, "phase", return_value="living")
    def test_rehearsal_never_pings_live_member(self,_phase):
        self.store.action(self.a,"wave",self.bk,nonce="pair-share-notify-v1")
        self.store.action(self.b,"wave",self.ak,nonce="pair-share-notify-v1")
        discord=FakeDiscord()
        with patch.dict(os.environ,{"KOTOBUKI_CONVERSE_NOTIFY_SENDER":"1"}):
            with TestClient(create_app(replace(self.cfg,test_open=True),self.store),base_url=self.cfg.base_url) as client:
                client.cookies.set("kotobuki_session","b")
                with patch("kotobuki.converse.httpx.AsyncClient",return_value=discord):
                    result=client.post("/api/converse",headers=self.headers,json={"target":self.ak})
                    self.assertEqual(result.status_code,200,result.text)
                    self.assertIn("REHEARSAL",discord.posts[0][1]["content"])
                    self.assertEqual(discord.posts[0][1]["allowed_mentions"],{"parse":[]})
                    self.assertIn("/channels/123/789/",result.json()["message_url"])

    def test_consent_retracted_on_private_choice_and_wave_deletion(self):
        self.store.action(self.a,"wave",self.bk,nonce="pair-share-notify-v1")
        self.store.action(self.b,"wave",self.ak,nonce="pair-share-v1")
        self.store.action(self.a,"visibility",enabled=False)
        self.store.action(self.a,"visibility",enabled=True)
        self.assertFalse(self.store.sky(self.b)["conversations"][self.ak]["partner_named"])
        with self.store.tx(True) as db:
            db.execute("DELETE FROM waves")
            self.assertEqual(db.execute("SELECT count(*) FROM conversation_wave_consent").fetchone()[0],0)

    @patch.object(Config, "phase", return_value="living")
    def test_failures_retry_only_if_confirmed_rejected(self, _phase):
        self.mutual()
        with TestClient(create_app(self.cfg,self.store), base_url=self.cfg.base_url) as client:
            client.cookies.set("kotobuki_session","a")
            def send(fake):
                with patch("kotobuki.converse.httpx.AsyncClient",return_value=fake):
                    return client.post("/api/converse",headers=self.headers,json={"target":self.bk})
            wrong=FakeDiscord(guild="999")
            self.assertEqual(send(wrong).status_code,424)
            self.assertEqual(wrong.posts,[])
            denied=FakeDiscord(status=403)
            self.assertEqual(send(denied).status_code,424)
            self.assertEqual(self.store.sky(self.a)["conversations"][self.bk]["state"],"ready")
            timeout=FakeDiscord(timeout=True)
            self.assertEqual(send(timeout).status_code,424)
            self.assertEqual(self.store.sky(self.a)["conversations"][self.bk]["state"],"uncertain")
            client.cookies.set("kotobuki_session","b")
            retry=FakeDiscord()
            self.assertEqual(send(retry).status_code,409)
            self.assertEqual(retry.posts,[])

    @patch.object(Config,"phase",return_value="gathering")
    def test_locked_no_delivery(self,_phase):
        self.mutual()
        with TestClient(create_app(self.cfg,self.store),base_url=self.cfg.base_url) as client:
            client.cookies.set("kotobuki_session","a")
            discord=FakeDiscord()
            with patch("kotobuki.converse.httpx.AsyncClient",return_value=discord):
                response=client.post("/api/converse",headers=self.headers,json={"target":self.bk})
                self.assertEqual(response.status_code,423)
                self.assertEqual(discord.posts,[])

if __name__=="__main__":
    unittest.main()
