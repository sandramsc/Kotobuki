from dataclasses import replace
from pathlib import Path
from unittest.mock import patch
from zoneinfo import ZoneInfo
import tempfile
import unittest
import httpx
from fastapi.testclient import TestClient
from kotobuki.api import create_app
from kotobuki.config import Config
from kotobuki.store import Store

class DiscordMock:
    def __init__(self, member=True): self.member=member
    async def __aenter__(self):return self
    async def __aexit__(self,*args):pass
    def response(self,url,data,status=200):
        return httpx.Response(status,json=data,request=httpx.Request("GET",url))
    async def post(self,url,**kwargs):
        assert "client_secret" in kwargs["data"]
        assert "redirect_uri" not in kwargs["data"]
        return self.response(url,{"access_token":"fake-access"})
    async def get(self,url,**kwargs):
        assert kwargs["headers"]["Authorization"]=="Bearer fake-access"
        if url.endswith("/users/@me"):
            return self.response(url,{"id":"555","username":"member","global_name":"First","discriminator":"0"})
        return self.response(url,{"nick":"Test Member","pending":False},200 if self.member else 404)

class ActivityTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        path=Path(self.temp.name)/"test.db"
        self.cfg=Config(False,"https://kotobuki.test","127.0.0.1",8000,path,ZoneInfo("Europe/Berlin"),"123","testtoken","1234","testsecret",frozenset(),"local-test-only-secret"*3,9,activity=True)
        self.store=Store(path,self.cfg.guild_id,self.cfg.secret)
        self.headers={"Origin":self.cfg.activity_origin,"X-Kotobuki-Request":"1"}
    def tearDown(self): self.temp.cleanup()
    @patch.object(Config,"phase",return_value="gathering")
    def test_activity_is_locked(self,_):
        with TestClient(create_app(self.cfg,self.store),base_url=self.cfg.activity_origin) as client:
            r=client.get("/")
            self.assertNotIn("X-Frame-Options",r.headers)
            self.assertIn("frame-ancestors https://discord.com",r.headers["content-security-policy"])
            self.assertEqual(client.post("/api/activity/start",headers=self.headers).status_code,423)
            self.assertEqual(client.get("/auth/discord").status_code,404)
            self.assertEqual(client.get("/api/sky").status_code,423)
    @patch.object(Config,"phase",return_value="living")
    def test_activity_signin_session_origin_state_avatar(self,_):
        with TestClient(create_app(self.cfg,self.store),base_url=self.cfg.activity_origin) as client:
            self.assertEqual(client.post("/api/activity/start",headers={**self.headers,"Origin":"https://attacker.test"}).status_code,403)
            state=client.post("/api/activity/start",headers=self.headers).json()["state"]
            with patch("kotobuki.api.httpx.AsyncClient",return_value=DiscordMock()):
                done=client.post("/api/activity/exchange",headers=self.headers,json={"code":"test","state":state})
            self.assertEqual(done.status_code,200,done.text)
            self.assertEqual(done.json()["access_token"],"fake-access")
            self.assertEqual(client.post("/api/activity/exchange",headers=self.headers,json={"code":"test","state":state}).status_code,400)
            auth={**self.headers,"Authorization":"Bearer "+done.json()["session"]}
            self.assertEqual(client.get("/api/sky").status_code,401)
            sky=client.get("/api/sky",headers=auth)
            self.assertEqual(sky.status_code,200)
            self.assertEqual(sky.json()["stars"][0]["name"],"Test Member")
            self.assertIn("/embed/avatars/",sky.json()["stars"][0]["avatar"])
            self.assertEqual(client.post("/api/action",headers=auth,json={"action":"awaken"}).status_code,200)
            self.assertEqual(client.post("/api/logout",headers=auth).status_code,200)
            self.assertEqual(client.get("/api/sky",headers=auth).status_code,401)
    @patch.object(Config,"phase",return_value="living")
    def test_nonmember_cannot_receive_session(self,_):
        with TestClient(create_app(self.cfg,self.store),base_url=self.cfg.activity_origin) as client:
            state=client.post("/api/activity/start",headers=self.headers).json()["state"]
            with patch("kotobuki.api.httpx.AsyncClient",return_value=DiscordMock(False)):
                done=client.post("/api/activity/exchange",headers=self.headers,json={"code":"test","state":state})
            self.assertEqual(done.status_code,403)
            self.assertEqual(self.store.stats()["visited"],0)
