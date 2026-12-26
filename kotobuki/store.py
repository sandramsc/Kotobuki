"""Atomic single-guild database. Visible member profiles are restricted to verified guild members."""
from contextlib import contextmanager
import hashlib
import hmac
import sqlite3
import time
from pathlib import Path
from . import converse

class StoreError(Exception):
    pass

def digest(s):
    return hashlib.sha256(s.encode()).hexdigest()

class Store:
    def __init__(self, path: Path, guild: str, secret: str):
        self.path, self.guild, self.secret = Path(path), str(guild), secret.encode()
    @contextmanager
    def tx(self, write=False):
        db = sqlite3.connect(self.path, timeout=15)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("PRAGMA busy_timeout=15000")
        try:
            db.execute("BEGIN IMMEDIATE" if write else "BEGIN")
            yield db
            db.commit()
        except BaseException:
            db.rollback()
            raise
        finally:
            db.close()
    def initialize(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(self.path) as db:
            db.execute("PRAGMA journal_mode=WAL")
        with self.tx(True) as db:
            db.executescript("""
            CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY, value TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS members(
                number INTEGER PRIMARY KEY AUTOINCREMENT, discord_id TEXT UNIQUE NOT NULL,
                star_key TEXT UNIQUE NOT NULL, active INTEGER NOT NULL DEFAULT 1,
                discoverable INTEGER NOT NULL DEFAULT 0, name TEXT, handle TEXT, avatar TEXT,
                awakened INTEGER NOT NULL DEFAULT 0, visited INTEGER NOT NULL DEFAULT 0);
            CREATE TABLE IF NOT EXISTS hidden_profiles(member INTEGER PRIMARY KEY REFERENCES members(number));
            CREATE TABLE IF NOT EXISTS discoveries(viewer INTEGER REFERENCES members(number), target INTEGER REFERENCES members(number), PRIMARY KEY(viewer,target));
            CREATE TABLE IF NOT EXISTS waves(sender INTEGER REFERENCES members(number), receiver INTEGER REFERENCES members(number), PRIMARY KEY(sender,receiver));
            CREATE TABLE IF NOT EXISTS lights(sender INTEGER REFERENCES members(number), receiver INTEGER REFERENCES members(number), PRIMARY KEY(sender,receiver));
            CREATE TABLE IF NOT EXISTS constellations(member INTEGER REFERENCES members(number), created INTEGER, nonce TEXT, PRIMARY KEY(member,nonce));
            CREATE TABLE IF NOT EXISTS sessions(token TEXT PRIMARY KEY, member INTEGER REFERENCES members(number), expires INTEGER NOT NULL);
            CREATE TABLE IF NOT EXISTS oauth_states(token TEXT PRIMARY KEY, expires INTEGER NOT NULL);
            CREATE TABLE IF NOT EXISTS rate(member INTEGER REFERENCES members(number), minute INTEGER, count INTEGER, PRIMARY KEY(member,minute));
            CREATE TABLE IF NOT EXISTS snapshots(day TEXT PRIMARY KEY, artwork BLOB NOT NULL, stats TEXT NOT NULL);
            CREATE INDEX IF NOT EXISTS sessions_exp_idx ON sessions(expires);
            CREATE INDEX IF NOT EXISTS waves_receiver_idx ON waves(receiver,sender);
            """)
            old = db.execute("SELECT value FROM settings WHERE key='guild'").fetchone()
            if old and old[0] != self.guild:
                raise StoreError("Database belongs to another guild.")
            db.execute("INSERT OR IGNORE INTO settings VALUES ('guild',?)", (self.guild,))
            db.execute("INSERT OR IGNORE INTO settings VALUES ('state','idle')")
            # The old schema did not distinguish an explicit opt-out from a
            # visited member's default-private state. Preserve both conservatively.
            if not db.execute("SELECT 1 FROM settings WHERE key='default_discovery_v1'").fetchone():
                db.execute("INSERT OR IGNORE INTO hidden_profiles SELECT number FROM members WHERE visited=1 AND discoverable=0")
                db.execute("INSERT INTO settings VALUES ('default_discovery_v1','1')")
            converse.initialize(db)
    def star_key(self, discord_id):
        return hmac.new(self.secret, ("star:" + str(discord_id)).encode(), hashlib.sha256).hexdigest()[:32]
    def _ensure(self, db, discord_id):
        db.execute("INSERT OR IGNORE INTO members(discord_id,star_key) VALUES (?,?)", (str(discord_id), self.star_key(discord_id)))
        return db.execute("SELECT * FROM members WHERE discord_id=?", (str(discord_id),)).fetchone()
    def sync_members(self, ids, profiles=None):
        """Only call after a full successful Discord enumeration; never deactivate on partial fetch."""
        ids = sorted(set(map(str, ids)))
        with self.tx(True) as db:
            db.execute("CREATE TEMP TABLE eligible(discord_id TEXT PRIMARY KEY)")
            db.executemany("INSERT INTO eligible VALUES (?)", ((x,) for x in ids))
            db.executemany("INSERT OR IGNORE INTO members(discord_id,star_key) VALUES (?,?)", ((x,self.star_key(x)) for x in ids))
            db.execute("UPDATE members SET active=1 WHERE discord_id IN (SELECT discord_id FROM eligible)")
            db.execute("UPDATE members SET active=0, discoverable=0,name=NULL,handle=NULL,avatar=NULL WHERE discord_id NOT IN (SELECT discord_id FROM eligible)")
            db.execute("DELETE FROM sessions WHERE member IN (SELECT number FROM members WHERE active=0)")
            if profiles is not None:
                db.executemany(
                    """UPDATE members SET name=?,handle=?,avatar=?,
                       discoverable=CASE WHEN EXISTS
                       (SELECT 1 FROM hidden_profiles h WHERE h.member=members.number)
                       THEN 0 ELSE 1 END
                       WHERE discord_id=? AND active=1""",
                    ((str(name)[:100], str(handle)[:100], avatar, str(uid))
                     for uid, name, handle, avatar in profiles),
                )
        return len(ids)
    def login_member(self, discord_id, name, handle, avatar):
        with self.tx(True) as db:
            me = self._ensure(db, discord_id)
            # Discoverable by default; an explicit privacy choice is retained.
            db.execute("""UPDATE members SET active=1, visited=1, name=?,handle=?,avatar=?,
                       discoverable=CASE WHEN EXISTS (SELECT 1 FROM hidden_profiles h
                           WHERE h.member=members.number) THEN 0 ELSE 1 END WHERE number=?""",
                       (name[:100], handle[:100], avatar, me["number"]))
            return me["number"]
    def create_oauth_state(self, token):
        with self.tx(True) as db:
            db.execute("DELETE FROM oauth_states WHERE expires<=?",(int(time.time()),))
            db.execute("INSERT INTO oauth_states VALUES (?,?)",(digest(token),int(time.time())+600))
    def consume_oauth_state(self, token):
        with self.tx(True) as db:
            key=digest(token)
            row=db.execute("SELECT expires FROM oauth_states WHERE token=?",(key,)).fetchone()
            db.execute("DELETE FROM oauth_states WHERE token=?",(key,))
            return bool(row and row[0]>time.time())
    def create_session(self, token, member, duration=86400):
        with self.tx(True) as db:
            db.execute("DELETE FROM sessions WHERE expires<=?",(int(time.time()),))
            db.execute("INSERT INTO sessions VALUES (?,?,?)",(digest(token),member,int(time.time())+duration))
    def session_member(self, token, allowed=None):
        if not token:return None
        with self.tx() as db:
            row=db.execute("""SELECT m.number,m.discord_id FROM sessions s JOIN members m ON m.number=s.member
                              WHERE s.token=? AND s.expires>? AND m.active=1""",(digest(token),int(time.time()))).fetchone()
            if row and allowed is not None and row["discord_id"] not in {str(uid) for uid in allowed}:
                return None
            return row[0] if row else None
    def revoke_session(self, token):
        if token:
            with self.tx(True) as db: db.execute("DELETE FROM sessions WHERE token=?",(digest(token),))
    def settings(self):
        with self.tx() as db: return dict(db.execute("SELECT key,value FROM settings"))
    def settings_set(self, **items):
        with self.tx(True) as db: db.executemany("INSERT OR REPLACE INTO settings VALUES (?,?)",((k,str(v)) for k,v in items.items()))
    def _stats(self, db):
        def count(sql): return db.execute(sql).fetchone()[0]
        return {
            "stars":count("SELECT count(*) FROM members WHERE active=1"),
            "visited":count("SELECT count(*) FROM members WHERE active=1 AND visited=1"),
            "awakened":count("SELECT count(*) FROM members WHERE active=1 AND awakened=1"),
            "encounters":count("SELECT count(*) FROM (SELECT DISTINCT min(viewer,target), max(viewer,target) FROM discoveries)"),
            "waves":count("SELECT count(*) FROM waves"),
            "lights":count("SELECT count(*) FROM lights"),
            "connections":count("""SELECT count(*) FROM waves a JOIN waves b ON a.sender=b.receiver AND a.receiver=b.sender WHERE a.sender<a.receiver""")
        }
    def stats(self):
        with self.tx() as db: return self._stats(db)
    def public_art(self):
        with self.tx() as db:
            return [(r["star_key"], bool(r["awakened"])) for r in db.execute("SELECT star_key,awakened FROM members WHERE active=1 ORDER BY number")]
    def sky(self, member):
        with self.tx() as db:
            rows=list(db.execute("SELECT * FROM members WHERE active=1 ORDER BY number"))
            me=next((x for x in rows if x["number"]==member),None)
            if not me: raise StoreError("Member not active.")
            stars=[]
            for row in rows:
                visible=row["number"]==member or bool(row["discoverable"])
                stars.append({"id":row["star_key"],"number":row["number"],"name":row["name"] if visible else None,
                              "handle":row["handle"] if visible else None,"avatar":row["avatar"] if visible else None,
                              "discoverable":bool(row["discoverable"]),"glow":bool(row["awakened"]) if visible else False,"mine":row["number"]==member})
            def ids(query):
                return [r[0] for r in db.execute(query,(member,))]
            return {"stars":stars,"me":me["star_key"],"awakened":bool(me["awakened"]),
                    "discoverable":bool(me["discoverable"]),
                    "discovered":ids("SELECT m.star_key FROM discoveries d JOIN members m ON m.number=d.target WHERE d.viewer=? AND m.active=1"),
                    "waved":ids("SELECT m.star_key FROM waves w JOIN members m ON m.number=w.receiver WHERE w.sender=? AND m.active=1"),
                    "light":ids("SELECT m.star_key FROM lights w JOIN members m ON m.number=w.receiver WHERE w.sender=? AND m.active=1"),
                    "incoming":ids("SELECT m.star_key FROM waves w JOIN members m ON m.number=w.sender WHERE w.receiver=? AND m.active=1 AND m.discoverable=1"),
                    "connected":ids("""SELECT m.star_key FROM waves w JOIN waves b ON b.sender=w.receiver AND b.receiver=w.sender
                                       JOIN members m ON m.number=w.receiver WHERE w.sender=? AND m.active=1 AND m.discoverable=1"""),
                    "conversations":converse.view(db,member,self.guild),
                    "next_wave":converse.next_wave(db,member),
                    "my_stats":{
                        "waves_received":db.execute("SELECT count(*) FROM waves WHERE receiver=?",(member,)).fetchone()[0],
                        "waves_sent":db.execute("SELECT count(*) FROM waves WHERE sender=?",(member,)).fetchone()[0],
                        "lights_received":db.execute("SELECT count(*) FROM lights WHERE receiver=?",(member,)).fetchone()[0],
                        "connections":db.execute("""SELECT count(*) FROM waves w JOIN waves b ON b.sender=w.receiver AND b.receiver=w.sender WHERE w.sender=?""",(member,)).fetchone()[0]
                    },
                    "stats":self._stats(db)}
    def action(self, member, action, target=None, enabled=None, nonce=None):
        now=int(time.time())
        with self.tx(True) as db:
            me=db.execute("SELECT * FROM members WHERE number=? AND active=1",(member,)).fetchone()
            if not me: raise StoreError("Member not active.")
            minute=now//60
            db.execute("DELETE FROM rate WHERE minute<?",(minute-2,))
            db.execute("INSERT INTO rate VALUES (?,?,1) ON CONFLICT(member,minute) DO UPDATE SET count=count+1",(member,minute))
            if db.execute("SELECT count FROM rate WHERE member=? AND minute=?",(member,minute)).fetchone()[0]>90: raise StoreError("Slow down and try again in a minute.")
            if action=="awaken":
                db.execute("UPDATE members SET awakened=1 WHERE number=?",(member,))
            elif action=="visibility":
                if not isinstance(enabled,bool): raise StoreError("Invalid visibility.")
                db.execute("UPDATE members SET discoverable=? WHERE number=?",(int(enabled),member))
                if enabled:
                    db.execute("DELETE FROM hidden_profiles WHERE member=?", (member,))
                else:
                    db.execute("INSERT OR IGNORE INTO hidden_profiles VALUES (?)", (member,))
                    db.execute("DELETE FROM conversation_wave_consent WHERE sender=?", (member,))
            elif action in ("discover","wave","light"):
                other=db.execute("SELECT * FROM members WHERE star_key=? AND active=1",(target,)).fetchone()
                if not other or other["number"]==member: raise StoreError("Choose another star.")
                if action=="discover":
                    db.execute("INSERT OR IGNORE INTO discoveries VALUES (?,?)",(member,other["number"]))
                else:
                    if not me["discoverable"] or not other["discoverable"]: raise StoreError("One of these stars is private.")
                    table="waves" if action=="wave" else "lights"
                    db.execute(f"INSERT OR IGNORE INTO {table} VALUES (?,?)",(member,other["number"]))
                    if action=="wave":
                        converse.record_wave_consent(db,member,other["number"],nonce)
                        converse.ensure(db,member,other["number"])
            else: raise StoreError("Unknown action.")
        return self.sky(member)
    def save_snapshot(self, day, artwork, stats):
        with self.tx(True) as db:
            db.execute("INSERT OR REPLACE INTO snapshots VALUES (?,?,?)",(day,artwork,stats))
    def deactivate(self, discord_id):
        with self.tx(True) as db:
            db.execute("UPDATE members SET active=0,discoverable=0,name=NULL,handle=NULL,avatar=NULL WHERE discord_id=?",(str(discord_id),))
            db.execute("DELETE FROM sessions WHERE member IN (SELECT number FROM members WHERE discord_id=?)",(str(discord_id),))

    def seed_demo(self):
        """A separate simulated directory, persisted in the demo database."""
        if self.guild != "demo": raise StoreError("Demo cannot seed a production guild.")
        names=["Amara","Nia","Kwame","Zuri","Kofi","Amani","Imani","Sade","Jamal","Ayana","Tariq","Noah","Maya","Malik","Sanaa","Jordan","Zola","Dara","Asha","Kai","Sam","Demi","Riley","Ari","Morgan","Jules","Sky","Tobi","Nala","Ellis","Emery","Reese","Ayo","Tayo","Rae","Jay","Kaya","Sage","Milan","Aden"]
        tags=["Nebula","Byte","Moon","Nova","Orbit","Spark","Solis","River","Lumen","Dawn","Code","Atlas","Cosmos","Star","Pixel","Aurora","Comet","Echo","Cloud","Zenith","Cedar","Sable","Bloom","Wren","Aster","Vale","Juniper","Skye","Saffron","Cobalt","Wave","Lyra","Indigo","Ember","Pallas","Vega","Clover","Aria","Delta","Tide","Nexus","Terra","Halo","Zen","Opal","Ash","Iris","Onyx","Sol","Quest"]
        with self.tx(True) as db:
            for i in range(2000):
                uid=f"demo-{i+1:04d}"; name="Your star" if i==26 else names[i%40]+" "+tags[i//40]
                handle="@you" if i==26 else "@"+name.lower().replace(" ","_")+"_"+str(i+1)
                db.execute("INSERT OR IGNORE INTO members(discord_id,star_key,discoverable,name,handle) VALUES (?,?,1,?,?)",(uid,self.star_key(uid),name,handle))
            return db.execute("SELECT number FROM members WHERE discord_id='demo-0027'").fetchone()[0]
    def demo_member(self):
        if self.guild != "demo": raise StoreError("Demo cannot access a production guild.")
        with self.tx(True) as db:
            row=db.execute("SELECT number FROM members WHERE discord_id='demo-0027'").fetchone()
            if not row:raise StoreError("Demo directory is missing.")
            db.execute("UPDATE members SET visited=1 WHERE number=?",(row[0],))
            return row[0]
    def simulate_wave_back(self, member, target):
        if self.guild != "demo":raise StoreError("Only simulated members may wave back automatically.")
        with self.tx(True) as db:
            other=db.execute("SELECT number,discoverable FROM members WHERE star_key=? AND active=1",(target,)).fetchone()
            me=db.execute("SELECT discoverable FROM members WHERE number=? AND active=1",(member,)).fetchone()
            if not other or not me or not other["discoverable"] or not me["discoverable"] or other["number"]==member:
                raise StoreError("Both demo stars must be discoverable.")
            if not db.execute("SELECT 1 FROM waves WHERE sender=? AND receiver=?",(member,other["number"])).fetchone():
                raise StoreError("Send a wave first.")
            db.execute("INSERT OR IGNORE INTO waves VALUES (?,?)",(other["number"],member))
            converse.ensure(db,member,other["number"])
        return self.sky(member)
