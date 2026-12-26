import io
import os
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from datetime import datetime
from pathlib import Path
from unittest.mock import patch
from urllib.parse import parse_qs,urlparse
from zoneinfo import ZoneInfo
import httpx
from fastapi.testclient import TestClient
from PIL import Image
from kotobuki.config import Config
from kotobuki.store import Store,StoreError
from kotobuki.api import create_app
from kotobuki.art import snapshot

class KotobukiTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.path=Path(self.temp.name)/"test.db"
        self.cfg=Config(False,"https://kotobuki.test","127.0.0.1",8000,self.path,ZoneInfo("Europe/Berlin"),"123","testtoken","1234","testsecret",frozenset(),"local-test-only-secret"*3,9)
        self.store=Store(self.path,self.cfg.guild_id,self.cfg.secret);self.store.initialize()
    def tearDown(self):
        self.temp.cleanup()
    def members(self):
        self.store.sync_members(["1","2","3"])
        a=self.store.login_member("1","Amara","@amara",None)
        b=self.store.login_member("2","Kwame","@kwame",None)
        c=self.store.login_member("3","Zuri","@zuri",None)
        return a,b,c
    def test_capacity_stable_identity_private(self):
        ids=[str(i+10000) for i in range(2000)]
        self.store.sync_members(ids)
        a=self.store.login_member(ids[0],"Member one","@one",None)
        data=self.store.sky(a)
        self.assertEqual(len(data["stars"]),2000)
        self.assertEqual(len(set(x["id"] for x in data["stars"])),2000)
        self.assertEqual(sum(x["name"] is not None for x in data["stars"]),1)
        keys=[x["id"] for x in data["stars"]]
        self.store.sync_members(reversed(ids))
        self.assertEqual(keys,[x["id"] for x in self.store.sky(a)["stars"]])
        self.assertEqual(data["stats"]["visited"],1)
    def test_default_discovery_waves_mutual_idempotent(self):
        a,b,c=self.members();bkey=self.store.sky(b)["me"];akey=self.store.sky(a)["me"]
        self.assertTrue(self.store.sky(a)["discoverable"])
        self.assertTrue(self.store.sky(b)["discoverable"])
        self.store.action(a,"wave",bkey);self.store.action(a,"wave",bkey)
        self.assertEqual(self.store.stats()["waves"],1)
        self.assertEqual(self.store.stats()["connections"],0)
        self.assertIn(akey,self.store.sky(b)["incoming"])
        self.store.action(b,"wave",akey)
        self.assertEqual(self.store.stats()["connections"],1)
        self.assertIn(bkey,self.store.sky(a)["connected"])
        self.store.action(b,"visibility",enabled=False)
        self.assertNotIn(bkey,self.store.sky(a)["connected"])
        self.assertIsNone(next(s for s in self.store.sky(a)["stars"] if s["id"]==bkey)["name"])
        with self.assertRaises(StoreError):self.store.action(a,"light",bkey)
    def test_roster_visible_without_visiting_and_private_choice_persists(self):
        profiles=[("1","One","@one","https://cdn.discordapp.com/embed/avatars/1.png"),
                  ("2","Two","@two","https://cdn.discordapp.com/embed/avatars/2.png")]
        self.store.sync_members(["1","2"],profiles)
        a=self.store.login_member(*profiles[0])
        sky=self.store.sky(a)
        self.assertEqual(sky["stats"]["visited"],1)
        other=next(s for s in sky["stars"] if not s["mine"])
        self.assertEqual(other["name"],"Two")
        self.assertTrue(other["discoverable"])
        self.assertEqual(other["avatar"],profiles[1][3])
        self.store.action(a,"wave",other["id"])
        b=self.store.login_member(*profiles[1])
        self.store.action(b,"visibility",enabled=False)
        self.store.sync_members(["1","2"],profiles)
        self.store.login_member(*profiles[1])
        self.assertFalse(self.store.sky(b)["discoverable"])
        self.assertIsNone(next(s for s in self.store.sky(a)["stars"] if s["id"]==other["id"])["name"])
        self.store.create_session("test-rehearsal-token",b)
        self.assertIsNone(self.store.session_member("test-rehearsal-token",{1}))
        self.assertEqual(self.store.session_member("test-rehearsal-token",{2}),b)
    def test_concurrent_awaken_and_encounter(self):
        a,b,_=self.members();key=self.store.sky(b)["me"];akey=self.store.sky(a)["me"]
        with ThreadPoolExecutor(max_workers=8) as pool:list(pool.map(lambda _:self.store.action(a,"awaken"),range(24)))
        self.assertEqual(self.store.stats()["awakened"],1)
        self.store.action(a,"discover",key);self.store.action(b,"discover",akey)
        self.assertEqual(self.store.stats()["encounters"],1)
        with self.assertRaises(StoreError):self.store.action(a,"constellation",nonce="removed")
    def test_sessions_deactivate_and_restart(self):
        a,b,_=self.members();self.store.create_session("secret-session",b);self.assertEqual(self.store.session_member("secret-session"),b)
        self.store.create_oauth_state("once");self.assertTrue(self.store.consume_oauth_state("once"));self.assertFalse(self.store.consume_oauth_state("once"))
        self.store.sync_members(["1","3"]);self.assertIsNone(self.store.session_member("secret-session"))
        self.assertEqual(self.store.stats()["stars"],2)
        restarted=Store(self.path,self.cfg.guild_id,self.cfg.secret);restarted.initialize();self.assertEqual(restarted.stats()["stars"],2)
        with self.assertRaises(StoreError):Store(self.path,"other",self.cfg.secret).initialize()
    def test_snapshot(self):
        self.members();data=snapshot(self.store.public_art(),self.store.stats(),"gathering","2026-12-28")
        with Image.open(io.BytesIO(data)) as img:self.assertEqual(img.size,(1600,900));img.verify()
    @patch.object(Config,"phase",return_value="living")
    def test_api_security_and_actions(self,_phase):
        a,b,_=self.members();self.store.create_session("session-token",a)
        with TestClient(create_app(self.cfg,self.store),base_url=self.cfg.base_url) as client:
            self.assertEqual(client.get("/").status_code,200)
            self.assertEqual(client.get("/config.js").status_code,200)
            self.assertEqual(client.get("/api/sky").status_code,401)
            client.cookies.set("kotobuki_session","session-token")
            response=client.get("/api/sky");self.assertEqual(response.status_code,200)
            self.assertNotIn("discord_id",response.text)
            self.assertEqual(client.post("/api/action",json={"action":"awaken"}).status_code,403)
            headers={"Origin":self.cfg.base_url,"X-Kotobuki-Request":"1"}
            response=client.post("/api/action",headers=headers,json={"action":"awaken"})
            self.assertEqual(response.status_code,200,response.text);self.assertTrue(response.json()["awakened"])
            self.assertEqual(client.post("/api/logout",headers=headers).status_code,200)
            self.assertEqual(client.get("/api/sky").status_code,401)
    @patch.object(Config,"phase",return_value="living")
    def test_oauth_flow_mocked_discord(self,_phase):
        class FakeDiscord:
            async def __aenter__(self):return self
            async def __aexit__(self,*args):pass
            def resp(self,url,data):return httpx.Response(200,json=data,request=httpx.Request("GET",url))
            async def post(self,url,**kwargs):return self.resp(url,{"access_token":"fake-access"})
            async def get(self,url,**kwargs):
                return self.resp(url,{"id":"555","username":"test","global_name":"Test"} if url.endswith("/users/@me") else {"nick":"BPD Test","pending":False})
        with TestClient(create_app(self.cfg,self.store),base_url=self.cfg.base_url,follow_redirects=False) as client:
            begin=client.get("/auth/discord")
            self.assertEqual(begin.status_code,303)
            q=parse_qs(urlparse(begin.headers["location"]).query)
            state=q["state"][0]
            self.assertIn("guilds.members.read",q["scope"][0])
            self.assertEqual(client.get("/auth/discord/callback?code=fake&state=wrong").headers["location"],"/?auth_error=cancelled")
            # Failed callback clears the cookie; start a fresh attempt.
            begin=client.get("/auth/discord");state=parse_qs(urlparse(begin.headers["location"]).query)["state"][0]
            with patch("kotobuki.api.httpx.AsyncClient",return_value=FakeDiscord()):
                done=client.get("/auth/discord/callback",params={"code":"fake","state":state})
            self.assertEqual(done.headers["location"],"/")
            self.assertIn("HttpOnly",done.headers["set-cookie"])
            sky=client.get("/api/sky").json();self.assertEqual(sky["stats"]["stars"],1);self.assertEqual(sky["stars"][0]["name"],"BPD Test")
    @patch.object(Config,"phase",return_value="gathering")
    def test_live_lock_ignores_preview_header(self,_phase):
        a,b,_=self.members();self.store.create_session("session-token",a)
        headers={"Origin":self.cfg.base_url,"X-Kotobuki-Request":"1","X-Kotobuki-Preview":"1"}
        with TestClient(create_app(self.cfg,self.store),base_url=self.cfg.base_url) as client:
            client.cookies.set("kotobuki_session","session-token")
            self.assertEqual(client.get("/api/sky",headers=headers).status_code,423)
            self.assertEqual(client.post("/api/action",headers=headers,json={"action":"awaken"}).status_code,423)
            config=client.get("/api/config").json()
            self.assertEqual(config["stats"]["awakened"],0)
            self.assertNotIn("members",config)
    @patch.object(Config,"phase",return_value="gathering")
    def test_demo_preview_is_local_and_db_persists(self,_phase):
        path=Path(self.temp.name)/"demo.db";cfg=replace(self.cfg,demo=True,database=path,guild_id="demo")
        store=Store(path,"demo","test-secret")
        headers={"Origin":cfg.base_url,"X-Kotobuki-Request":"1","X-Kotobuki-Preview":"1"}
        with TestClient(create_app(cfg,store),base_url=cfg.base_url) as client:
            self.assertEqual(client.get("/auth/discord").status_code,404)
            self.assertEqual(client.get("/api/sky").status_code,423)
            data=client.get("/api/sky",headers=headers).json();self.assertEqual(len(data["stars"]),2000)
            target=next(s["id"] for s in data["stars"] if not s["mine"])
            for action in ("awaken","discover","wave","demo_wave_back","demo_wave_back"):
                response=client.post("/api/action",headers=headers,json={"action":action,"target":target})
                self.assertEqual(response.status_code,200,response.text)
            self.assertEqual(response.json()["my_stats"]["waves_received"],1)
            self.assertEqual(response.json()["my_stats"]["connections"],1)
        restarted=Store(path,"demo","test-secret")
        with TestClient(create_app(cfg,restarted),base_url=cfg.base_url) as client:
            data=client.get("/api/sky",headers=headers).json()
            self.assertTrue(data["awakened"]);self.assertEqual(data["my_stats"]["waves_received"],1)
            self.assertEqual(data["my_stats"]["connections"],1);self.assertEqual(data["stats"]["connections"],1)
            self.assertEqual(data["stats"]["waves"],2)
    def test_real_member_counts_survive_restart(self):
        a,b,c=self.members();akey=self.store.sky(a)["me"];bkey=self.store.sky(b)["me"]
        for member in [a,b,c]:self.store.action(member,"visibility",enabled=True)
        self.store.action(a,"wave",bkey);self.store.action(b,"wave",akey);self.store.action(c,"wave",akey)
        self.store.action(c,"wave",akey)
        restarted=Store(self.path,self.cfg.guild_id,self.cfg.secret);restarted.initialize()
        result=restarted.sky(a)
        self.assertEqual(result["my_stats"]["waves_received"],2)
        self.assertEqual(result["my_stats"]["connections"],1)
        self.assertEqual(restarted.stats()["connections"],1)
    def test_phases(self):
        zone=self.cfg.timezone
        self.assertEqual(self.cfg.phase(datetime(2026,12,31,23,59,tzinfo=zone)),"gathering")
        self.assertEqual(self.cfg.phase(datetime(2027,1,1,0,0,tzinfo=zone)),"living")
        self.assertEqual(self.cfg.phase(datetime(2027,1,8,0,0,tzinfo=zone)),"eternal")

if __name__=="__main__":unittest.main()
