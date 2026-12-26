"""Environment configuration; no credentials are ever written by the app."""
from dataclasses import dataclass
from datetime import datetime
import os
from pathlib import Path
from urllib.parse import urlparse
from zoneinfo import ZoneInfo
from dotenv import load_dotenv

@dataclass(frozen=True)
class Config:
    demo: bool
    base_url: str
    host: str
    port: int
    database: Path
    timezone: ZoneInfo
    guild_id: str
    token: str
    client_id: str
    client_secret: str
    admins: frozenset[int]
    secret: str
    daily_hour: int
    activity: bool = False
    test_open: bool = False
    rehearsal: bool = False
    rehearsal_users: frozenset[int] = frozenset()

    @classmethod
    def from_env(cls):
        load_dotenv()
        demo = os.getenv("KOTOBUKI_DEMO", "0") == "1"
        url = os.getenv("KOTOBUKI_PUBLIC_URL", "http://127.0.0.1:8000").rstrip("/")
        parsed = urlparse(url)
        if parsed.scheme not in ("https", "http") or not parsed.hostname or parsed.path or parsed.params or parsed.query or parsed.fragment or parsed.username or parsed.password:
            raise ValueError("KOTOBUKI_PUBLIC_URL must be an origin (no path, credentials or query).")
        if not demo and (parsed.scheme != "https" and parsed.hostname not in ("localhost", "127.0.0.1")):
            raise ValueError("Production requires a public HTTPS origin.")
        cfg = cls(demo, url, os.getenv("KOTOBUKI_HOST", "127.0.0.1"),
                  int(os.getenv("KOTOBUKI_PORT", "8000")), Path(os.getenv("KOTOBUKI_DB", "data/kotobuki.db")),
                  ZoneInfo(os.getenv("KOTOBUKI_TIMEZONE", "Europe/Berlin")),
                  os.getenv("KOTOBUKI_GUILD_ID", ""), os.getenv("KOTOBUKI_DISCORD_TOKEN", ""),
                  os.getenv("KOTOBUKI_CLIENT_ID", ""), os.getenv("KOTOBUKI_CLIENT_SECRET", ""),
                  frozenset(int(x.strip()) for x in os.getenv("KOTOBUKI_ADMIN_IDS", "").split(",") if x.strip()),
                  os.getenv("KOTOBUKI_SECRET", ""), int(os.getenv("KOTOBUKI_DAILY_HOUR", "9")),
                  os.getenv("KOTOBUKI_ACTIVITY", "1") == "1", os.getenv("KOTOBUKI_TEST_OPEN", "0") == "1")
        if not 0 <= cfg.daily_hour <= 23 or not 1 <= cfg.port <= 65535:
            raise ValueError("Invalid daily hour or port.")
        if not demo and (not cfg.guild_id.isdigit() or not cfg.client_id.isdigit() or not cfg.token or not cfg.client_secret or len(cfg.secret) < 32):
            raise ValueError("Set guild ID, bot token, OAuth client ID/secret and a random KOTOBUKI_SECRET of at least 32 characters.")
        if cfg.test_open and (cfg.demo or not cfg.activity or cfg.guild_id != os.getenv("KOTOBUKI_TEST_GUILD_ID", "") or not cfg.guild_id):
            raise ValueError("KOTOBUKI_TEST_OPEN is only for the explicitly configured test guild. Never enable on BPD.")
        return cfg

    @property
    def target(self):
        return datetime(2026, 12, 1, tzinfo=self.timezone) if self.test_open else datetime(2027, 1, 1, tzinfo=self.timezone)
    @property
    def end(self):
        return datetime(2027, 1, 8, tzinfo=self.timezone)
    @property
    def launch(self):
        return datetime(2026, 12, 28, tzinfo=self.timezone)
    @property
    def activity_origin(self):
        return f"https://{self.client_id}.discordsays.com"
    @property
    def callback(self):
        return self.base_url + "/auth/discord/callback"
    @property
    def secure(self):
        return self.base_url.startswith("https://")
    def phase(self, now=None):
        now = now or datetime.now(self.timezone)
        return "gathering" if now < self.target else "living" if now < self.end else "eternal"
