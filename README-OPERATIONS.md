# Kotobuki — Developer & Operator Guide

[Back to the project README](README.md)

This guide documents local development, single-operator rehearsal, safe test fixtures, Discord configuration, campaign launch and recovery. It is intended for maintainers of **The Sky We Share**. All examples use placeholders or disposable data; no live credentials or member IDs belong in this document.

## Contents

- [Requirements and installation](#requirements-and-installation)
- [Environment configuration](#environment-configuration)
- [Discord Activity setup](#discord-activity-setup)
- [Local hosting](#local-hosting)
- [Testing modes](#testing-modes)
- [Single-person rehearsal](#single-person-rehearsal)
- [Database backup and reset](#database-backup-and-reset)
- [Production launch checklist](#production-launch-checklist)
- [Terminal publishing fallback](#terminal-publishing-fallback)
- [Daily operation and restart](#daily-operation-and-restart)
- [Troubleshooting](#troubleshooting)
- [Repository hygiene](#repository-hygiene)

## Requirements and installation

Use the existing project root. On macOS, if the project is in Downloads:

```bash
cd ~/Downloads/kotobuki-activity
```

For a **fresh** installation (skip creating a virtual environment if the existing one works):

```bash
python3 --version
python3 -m venv .venv
source .venv/bin/activate
python --version
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
cp -n .env.example .env
```

Python 3.12 is recommended, obtainable from [python.org/downloads](https://www.python.org/downloads/) without Homebrew. Python 3.9.6 worked with compatible versions of the campaign dependencies; it is end-of-life and should be upgraded for future deployments. Do not clear an existing virtual environment mid-campaign. A `TypeError` involving `str | None` on Python 3.9 means newer syntax was used; use a supported interpreter or correct the annotation to `Optional[str]` in code intended to support 3.9.

Build the Embedded App SDK once per clean checkout (or when its dependencies/entry point change):

```bash
node --version
npm --version
npm ci
npm run build
```

Use `npm install` instead of `npm ci` if there is not yet a lockfile. Vite produces `kotobuki/web/generated/discord-sdk.js`. No separate `npm run dev`, Node server, SQL server or runtime AI API is required. The Python process serves the UI and API.

## Environment configuration

The production baseline for the 2027 campaign looks like this (replace every placeholder locally):

```dotenv
KOTOBUKI_DEMO=0
KOTOBUKI_ACTIVITY=1
KOTOBUKI_PUBLIC_URL=https://YOUR_PUBLIC_HOSTNAME
KOTOBUKI_HOST=127.0.0.1
KOTOBUKI_PORT=8000
KOTOBUKI_DB=data/kotobuki-bpd-2027.db
KOTOBUKI_TIMEZONE=Europe/Berlin
KOTOBUKI_GUILD_ID=YOUR_PRODUCTION_GUILD_ID
KOTOBUKI_DISCORD_TOKEN=YOUR_BOT_TOKEN
KOTOBUKI_CLIENT_ID=YOUR_APPLICATION_ID
KOTOBUKI_CLIENT_SECRET=YOUR_OAUTH_CLIENT_SECRET
KOTOBUKI_ADMIN_IDS=YOUR_OPERATOR_ID
KOTOBUKI_SECRET=YOUR_RANDOM_SECRET
KOTOBUKI_DAILY_HOUR=9
KOTOBUKI_TEST_OPEN=0
KOTOBUKI_TEST_GUILD_ID=YOUR_PRIVATE_TEST_GUILD_ID
KOTOBUKI_REHEARSAL=0
KOTOBUKI_REHEARSAL_TESTERS=
KOTOBUKI_CONVERSE_CHANNEL_ID=YOUR_CONVERSATION_CHANNEL_ID
KOTOBUKI_CONVERSE_TEST_CHANNEL_ID=YOUR_PRIVATE_REHEARSAL_CHANNEL_ID
KOTOBUKI_CONVERSE_NOTIFY_SENDER=1
```

For the sample `KOTOBUKI_PUBLIC_URL`, enter only the scheme and real hostname, not a path, query or a Discord channel link. A real Discord deployment needs a reachable HTTPS origin. Generate a **new secret for a new installation**:

```bash
python -c 'import secrets; print(secrets.token_urlsafe(48))'
```

Keep the same secret while using an existing database; it is used to derive stable star keys. Do not regenerate it as a routine restart step. Never paste Discord tokens, OAuth client secrets or app secrets into chat or public logs. Rotate any credentials that have been exposed, planning for associated session/identity effects.

| Variable | Description |
|---|---|
| `KOTOBUKI_DEMO` | `1` enables synthetic local data; `0` connects to Discord |
| `KOTOBUKI_ACTIVITY` | `1` for the Embedded App SDK; local demo can use `0` |
| `KOTOBUKI_PUBLIC_URL` | Public origin (HTTPS in a Discord deployment) |
| `KOTOBUKI_HOST`, `KOTOBUKI_PORT` | Local bind interface and port, normally `127.0.0.1:8000` |
| `KOTOBUKI_DB` | Base SQLite path; the launcher derives separate demo, test and rehearsal filenames |
| `KOTOBUKI_TIMEZONE` | IANA time zone; campaign default `Europe/Berlin` |
| `KOTOBUKI_GUILD_ID` | Numeric Discord server ID; must match bot installation and database |
| `KOTOBUKI_DISCORD_TOKEN` | Secret bot token |
| `KOTOBUKI_CLIENT_ID` | Numeric application ID, not server ID |
| `KOTOBUKI_CLIENT_SECRET` | Secret OAuth2 client secret, not the bot token |
| `KOTOBUKI_ADMIN_IDS` | Comma-separated authorised operator user IDs |
| `KOTOBUKI_SECRET` | Stable random server secret, at least 32 characters |
| `KOTOBUKI_DAILY_HOUR` | Hour of scheduled refresh in the campaign time zone (0–23) |
| `KOTOBUKI_TEST_OPEN` | Early unlock for a specified private test guild with fewer than 25 members; keep `0` live |
| `KOTOBUKI_TEST_GUILD_ID` | Numeric ID of the actual small test guild |
| `KOTOBUKI_REHEARSAL` | Opt-in private operator rehearsal; keep `0` live |
| `KOTOBUKI_REHEARSAL_TESTERS` | Comma-separated additional approved tester IDs; does not add bot administration rights |
| `KOTOBUKI_CONVERSE_CHANNEL_ID` | Production text channel for shared questions (empty disables sharing) |
| `KOTOBUKI_CONVERSE_TEST_CHANNEL_ID` | Explicitly approved private text channel for rehearsal/test posts; use a different channel from production |
| `KOTOBUKI_CONVERSE_NOTIFY_SENDER` | `1` enables one notification for an appropriately consenting wave partner in production; `0` uses quiet attribution |

### Validate without exposing secrets

```bash
python - <<'PY'
from pathlib import Path
from kotobuki.config import Config
cfg = Config.from_env()
print('Configuration:', Path('.env').resolve())
print('Demo:', cfg.demo, 'Activity:', cfg.activity, 'Test open:', cfg.test_open)
print('Database:', cfg.database)
print('Timezone:', cfg.timezone, 'Target:', cfg.target.isoformat())
print('Guild and client IDs configured:', cfg.guild_id.isdigit() and cfg.client_id.isdigit())
PY
```

This reads the base configuration, not the rehearsal override applied in `__main__.py`. Read the running API to verify actual mode (see below). `python-dotenv` normally preserves values already exported in the shell. If `.env` appears correct but a stale value persists, unset only the affected variable (for example `unset KOTOBUKI_CLIENT_ID`), save the correct `.env` and try again. Never print the complete environment to debug credentials.

## Discord Activity setup

1. Create a Discord application in the [Developer Portal](https://discord.com/developers/applications); use a team if required for the Activity's verification. Keep team membership limited to trusted maintainers.
2. In Bot settings, configure the bot token and enable **Server Members Intent**. Kotobuki excludes bots and pending members. Get all required privileged-intent approvals before production.
3. Enable **Activities**, choose the supported platforms and configure URL Mappings in the portal:

   | Prefix | Target |
   |---|---|
   | `/` | Your public origin hostname, without `https://` |
   | `/discord-cdn` | `cdn.discordapp.com` (avatar resource proxy) |

   The exact portal label can vary. Keep prefix `/` pointed at the same HTTPS origin as `KOTOBUKI_PUBLIC_URL`.
4. Install the application into the intended server using the `bot` and `applications.commands` scopes. Select that server explicitly; confirm the bot is actually present and that the configured guild ID is the **server ID**, not a channel ID.
5. In the intended channels grant Kotobuki the following permissions explicitly where needed (especially for private channels):

   | Permission | Countdown announcement | Conversation channel |
   |---|---|---|
   | View Channel | Required | Required |
   | Send Messages | Required | Required |
   | Embed Links | Required | Not needed for plain text |
   | Attach Files | Required | Not needed for plain text |
   | Read Message History | Required for tracked announcement/recovery | Recommended for checking delivery |

   Check the member roles' own ability to use Activities and view both channels. The bot itself does not need Administrator, Message Content Intent or voice permissions.
6. Configure the approved `#countdown-to-2027` channel and `#kotobuki-converse` channel. During rehearsals use an approved private conversation channel, or leave its test ID empty to suppress sharing.
7. Complete the applicable Discord Activity distribution/verification requirements before making the Activity available to the full community. A healthy bot does not prove that ordinary members can launch the Activity. An authorised non-operator must test entry when available.

Discord Embedded App SDK authorization requests `identify` and `guilds.members.read`. The server exchanges the authorization code, verifies the member in the configured guild, and issues a short-lived internal session. Do not bypass identity or membership checks to avoid Discord's native consent screen. The standalone `/auth/discord` callback route is a separate flow and is not the normal embedded mode. For an OAuth error, check the SDK authorization request, registered redirect requirements for the actual flow and the matching client ID/secret; do not arbitrarily mix the standalone and embedded redirect flows.

Official documentation: [Build an Activity](https://docs.discord.com/developers/activities/building-an-activity), [Activity networking](https://docs.discord.com/developers/activities/development-guides/networking), [Activity launch and lifecycle](https://docs.discord.com/developers/activities/how-activities-work), [Discord interactions](https://docs.discord.com/developers/interactions/overview).

## Local hosting

### Run the Python application

```bash
cd ~/Downloads/kotobuki-activity
source .venv/bin/activate
caffeinate -ims python -m kotobuki
```

Use the repository's actual location if different. Wait for `Uvicorn running on http://127.0.0.1:8000`, the Discord Gateway connection, `Kotobuki is online` and a successful eligible-member sync. Do not run a second instance with the same token. `caffeinate` helps keep macOS awake while the process runs; it is not a crash supervisor. Keep the computer powered, connected and the lid open. Voice-library warnings (PyNaCl and davey) are not blockers for canvas/audio playback inside an Activity.

### HTTPS origin: free Quick Tunnel (development / temporary hosting)

Install `cloudflared` using [Cloudflare's official download instructions](https://developers.cloudflare.com/cloudflare-one/connections/connect-networks/downloads/). The macOS arm64 package can be used without Homebrew. Verify the installer and follow platform security guidance; do not disable macOS security controls.

In a **second** terminal:

```bash
cloudflared --version
caffeinate -ims cloudflared tunnel --protocol http2 --url http://127.0.0.1:8000
```

The campaign used HTTP/2 after QUIC/network connectivity problems. Copy the `https://...trycloudflare.com` hostname from the output, set `KOTOBUKI_PUBLIC_URL` in `.env`, update the root URL Mapping in the Developer Portal, and restart **only Kotobuki** if necessary to reload configuration. If the quick tunnel already works, do not stop and recreate it merely to restart Python. When the quick tunnel is recreated its generated URL changes.

Quick Tunnels have no uptime guarantee, are intended for development/testing and have concurrency limits. A multi-day campaign hosted this way is a best-effort deployment, not a production SLA; there is no fixed five-day expiry promise. See [Quick Tunnel limitations](https://developers.cloudflare.com/tunnel/get-started/quick-tunnels/).

### Permanent named tunnel (optional)

**Confirm you have an authorised domain configured in Cloudflare before setting this up.** The named tunnel itself can be free; a new domain registration normally costs an annual fee. A healthy named tunnel without a public route does not provide a public Activity URL.

In Cloudflare, create the named tunnel, connect the macOS service if appropriate, then add a Published application route with an authorised hostname, empty path and service URL `http://127.0.0.1:8000`. Check the rules with [Cloudflare's tunnel setup guide](https://developers.cloudflare.com/tunnel/get-started/). Verify the public hostname before switching the Discord mapping and `.env`.

macOS permits only one Cloudflared service registration by default. A pre-existing service may belong to another application. Inspect it using `sudo launchctl list | grep cloudflared`; do not remove unrelated services. If you have intentionally created an unused Kotobuki service, `sudo cloudflared service uninstall` removes its registration (not the binary), after confirming no other origin depends on it. If you do not have a domain, skip named-tunnel setup. A persistent tunnel does not keep Python, SQLite or your Mac running by itself.

### Verify all three layers

In a new terminal with the virtual environment active and the project root current:

```bash
PUBLIC_URL=$(python -c 'from kotobuki.config import Config; print(Config.from_env().base_url)')
CLIENT_ID=$(python -c 'from kotobuki.config import Config; print(Config.from_env().client_id)')
for url in 'http://127.0.0.1:8000' "$PUBLIC_URL" "https://${CLIENT_ID}.discordsays.com"; do
  curl -sS --max-time 15 -o /dev/null -w "%{http_code} $url\n" "$url/"
done
```

Each should return HTTP 200. This verifies HTTP reachability, not identity, authorization or functionality. Confirm the full embedded launch in Discord separately. The temporary public origin and the Discord proxy are distinct URLs; the proxy hostname is derived from the application ID.

Read the current public state (the endpoint contains aggregate, not member-level information):

```bash
curl -fsS http://127.0.0.1:8000/api/config | python -m json.tool
```

For a pre-midnight production launch, expect `demo=false`, `activity=true`, `test_open=false`, `phase="gathering"` and the real member count. After January 1, expect `living`; from January 8, `eternal`. Never manually advance the production server clock or patch the production API to unlock social actions.

## Testing modes

| Mode | Effective SQLite path (from `data/example.db`) | Uses Discord? | Public sharing / notifications |
|---|---|---|---|
| Demo | `data/example-demo.db` | No | None; synthetic roster and simulated actions |
| Private small test server | `data/example-test.db` | Yes, test guild | Test conversation channel only; labelled, no pings |
| Operator rehearsal | `data/example-rehearsal.db` | Yes, configured guild, authorized testers | Private test channel only; labelled, no pings |
| Production | `data/example.db` | Yes | Explicit member sharing, consented notification only |

These suffixes are **added by `kotobuki/__main__.py`**. Set the base path in `KOTOBUKI_DB`, not the derived file. Every mode should use separate data; never point `KOTOBUKI_DB` at a generated rehearsal file for production. The code stores a guild ID in the database and rejects a conflicting guild.

### Offline visual testing (recommended for UI development)

Stop the live process only if the campaign is not open; otherwise use a separate checkout with a different unused port and no tunnel. To test on port 8001 while production is on 8000:

```bash
KOTOBUKI_DEMO=1 KOTOBUKI_ACTIVITY=0 KOTOBUKI_TEST_OPEN=0 KOTOBUKI_REHEARSAL=0 KOTOBUKI_DB=data/kotobuki-local.db KOTOBUKI_PORT=8001 KOTOBUKI_PUBLIC_URL=http://127.0.0.1:8001 python -m kotobuki
```

Open `http://127.0.0.1:8001`, use the Campaign desk to preview January 1, and interact with a synthetic star:

1. Find or awaken your own star.
2. Discover another star and send a wave.
3. Select **Simulate a wave back** (demo only) to create a reciprocal connection.
4. Inspect the counters, prompt, visibility and replay controls. No real Discord message or notification is sent.

### Offline automated tests

From the project root:

```bash
python -m unittest discover -s tests -v
node tests/frontend.cjs
npm run build
node --check kotobuki/web/app.js
node --check kotobuki/web/activity.js
```

If the soundtrack update is installed, also run `node --check kotobuki/web/music.js`. Run the CI-equivalent commands after code changes. These tests are bundled in the source; they mock Discord/HTTP requests rather than contacting a live server. They do not prove that an Activity will launch on every device.

### Private test-server early unlock

In a test-only `.env` set `KOTOBUKI_GUILD_ID` and `KOTOBUKI_TEST_GUILD_ID` to the same actual private test server, set `KOTOBUKI_TEST_OPEN=1`, `KOTOBUKI_REHEARSAL=0`, `KOTOBUKI_DEMO=0`, and use a distinct base DB such as `data/kotobuki-sandbox.db`. Startup restricts early unlock to a guild with fewer than 25 members. The bot must be installed there. Use two test accounts for real mutual waves and delivery; set only the test conversation channel. Stop that process before restoring production settings.

## Single-person rehearsal

When colleagues are unavailable, the integrated rehearsal mode lets an authorised operator test the unlocked Activity against a separate copy of the roster. It temporarily replaces the public countdown on the same origin. **Only do this in a private, approved testing window before members have access**; after launch, use an isolated demo or separate test app instead. Rehearsal copies community profile data, so keep its database private. Never publish/refresh the real announcement while in rehearsal.

1. Stop the production process. Keep the tunnel if it will serve the private test and you have restricted access to the channel.
2. Leave the normal guild, token, app ID, stable secret and base production DB configured. Ensure `KOTOBUKI_DEMO=0`, `KOTOBUKI_ACTIVITY=1`, `KOTOBUKI_TEST_OPEN=0`, and configured `KOTOBUKI_ADMIN_IDS`. If using sharing, set `KOTOBUKI_CONVERSE_TEST_CHANNEL_ID` to an approved private test text channel different from the public conversation channel. Optional `KOTOBUKI_REHEARSAL_TESTERS` adds approved testers.
3. Start rehearsal with the **integrated** mode:

```bash
KOTOBUKI_REHEARSAL=1 KOTOBUKI_TEST_OPEN=0 python -m kotobuki
```

Look for `REHEARSAL ONLY` in the logs and the `-rehearsal.db` filename, then wait for the full roster sync. Note that `test_open=true` in the running API is expected in rehearsal. The authorization gate limits rehearsal access to configured operators and invited test accounts. Rehearsal does not constitute a real wave on behalf of another member.

4. Open the Activity with your operator account. Verify Find my star, real profile avatar, Discover, Search, Awaken, Wave, Light, private visibility, zoom, soundtrack and the centre **Experience the convergence** button. Wave to a discoverable star with no existing mutual connection.
5. In another terminal, with `.venv` active and the project root current, run the supplied standalone helper:

```bash
python tools/kotobuki-testing.py --simulate-wave-back
```

Confirm the rehearsal-only operation when prompted. The helper requires exactly one configured operator and a separate, existing rehearsal DB. It checks the running unlocked mode and the rehearsal DB's aggregate statistics against the local API, verifies the roster and chooses the most recent unanswered outgoing wave. It creates a **quiet rehearsal fixture** using the normal `Store.action` method, not the Discord API. No real account acts or receives a ping. Do not interpret the other member's simulated consent as actual consent. To verify consented production notification semantics, rely on the mocked tests and a genuine two-person test with approval; never fabricate live consent.

6. Reopen or refresh the Activity. Under your star, inspect the pending wave. Open the partner's star; the mutual connection should reveal a starter. Select **Take conversation to Discord** to test posting into the private rehearsal channel. Verify the post is labelled `REHEARSAL · test conversation`, pair attribution is displayed according to the test consent record, no notification is sent and the second attempt returns the existing message rather than posting again. If a prior received wave is awaiting a starter, complete it first or begin a fresh rehearsal DB; the queue deliberately reveals one pending wave at a time.

For a read-only channel-permissions check:

```bash
python tools/kotobuki-testing.py --check-test-channel
```

The helper prints HTTP status/error codes and effective channel permissions, without sending a message. The earlier one-time installers `kotobuki-paired-conversations.py` and `kotobuki-converse-refinement.py` had equivalent flags; **do not run those installers without arguments on a finished project**. The reusable helper is deliberately separate from source-patching code.

### Finish rehearsal and restore the countdown

Stop the rehearsal process using Ctrl+C. Set `KOTOBUKI_REHEARSAL=0` and `KOTOBUKI_TEST_OPEN=0` in `.env`. Leave the original production DB selected. Start again with the production command:

```bash
KOTOBUKI_REHEARSAL=0 KOTOBUKI_TEST_OPEN=0 caffeinate -ims python -m kotobuki
```

Use `/kotobuki status` to verify the real phase, roster and existing counters. Confirm `/api/config` shows `test_open=false`. The live interaction counts remain whatever the production database already contained (zero on a brand-new campaign); rehearsal actions are **not merged** back. Close all test sessions and remove any labelled test messages from the private rehearsal channel if approved.

## Database backup and reset

### Back up before a release or configuration change

SQLite uses WAL journalling. Do not copy just the main `.db` file while a write may be in progress. This example uses SQLite's consistent backup API and refuses to create a backup from a missing database:

```bash
python - <<'PY'
from datetime import datetime
from pathlib import Path
import sqlite3
from kotobuki.config import Config
cfg = Config.from_env()
src = cfg.database.resolve()
if not src.is_file():
    raise SystemExit('Configured base database does not exist.')
folder = Path('data/backups')
folder.mkdir(parents=True, exist_ok=True)
dst = folder / (src.stem + '-' + datetime.now().strftime('%Y%m%d-%H%M%S-%f') + '.db')
with sqlite3.connect(src.as_uri() + '?mode=ro', uri=True) as db:
    with sqlite3.connect(dst) as backup:
        db.backup(backup)
print('Private backup:', dst)
PY
```

This backs up the base DB configured in `.env`, not the derived test/rehearsal DB. Keep backups private, outside Git, protected by local file permissions and retained according to the community policy.

### Reset a rehearsal without touching production

Stop rehearsal and its helper first. Choose a **new, unused base path for rehearsal only** or archive the existing derived rehearsal database and its `-wal`/`-shm` sidecars together after shutdown. For example, with the original production `.env` unchanged:

```bash
KOTOBUKI_REHEARSAL=1 KOTOBUKI_TEST_OPEN=0 KOTOBUKI_DB=data/kotobuki-ui-rehearsal-round2.db python -m kotobuki
```

This creates `data/kotobuki-ui-rehearsal-round2-rehearsal.db`. To simulate a return wave for that round, pass the **same base override** to the helper in the second terminal:

```bash
KOTOBUKI_DB=data/kotobuki-ui-rehearsal-round2.db python tools/kotobuki-testing.py --simulate-wave-back
```

After testing, stop the process and start using the unchanged production `.env` with rehearsal off. Do not delete the live database in order to reset previews. For a genuinely new live campaign, establish a new database path with explicit moderator approval before publishing. The announcement references and statistics are stored together; switching a running campaign to a new DB can orphan an existing announcement and cause duplicate posts. There is intentionally no general-purpose "wipe live data" helper.

## Production launch checklist

- [ ] The Activity is approved for the intended server, platforms and users; normal member entry has been verified.
- [ ] Required Discord intents, guild ID and channel permission overwrites are correct.
- [ ] The correct public origin and Discord URL Mappings are reachable (three HTTP checks pass).
- [ ] Credentials are private; the `.env` file and DB files are ignored by Git.
- [ ] `KOTOBUKI_DEMO=0`, `KOTOBUKI_REHEARSAL=0`, `KOTOBUKI_TEST_OPEN=0`, `KOTOBUKI_ACTIVITY=1`.
- [ ] Correct production database, stable secret, timezone, target date; fresh campaign expected to have zero interaction counters.
- [ ] Member count matches eligible members; profile discovery and privacy policy communicated.
- [ ] Test conversation channel is isolated from the production channel; no rehearsal pings were sent.
- [ ] UI, avatars, private received-wave stats, mutual-wave queue, conversation share, duplicate prevention, soundtrack, and convergence verified in rehearsal.
- [ ] Local app and HTTPS tunnel running independently; Mac powered/awake, backups and recovery plan available.
- [ ] One tracked announcement published; `/kotobuki status` shows `running` rather than `idle`.
- [ ] Countdown matches the live campaign, entry button opens reliably, approved channel is accessible to community members.

### Normal launch using Discord commands

Run in the configured server with the production process running:

```text
/kotobuki setup channel:#countdown-to-2027
/kotobuki status
/kotobuki start
/kotobuki status
```

If a tracked announcement already exists, use `/kotobuki refresh` rather than creating a duplicate. `/kotobuki enter` posts an entrance-only message; it does not set up scheduled campaign updates. Do not use it as the primary publishing command when you already have the tracked announcement.

## Terminal publishing fallback

When slash commands repeatedly show `The application did not respond` / Discord error 10062, use the included **pre-midnight** publisher. This is the original campaign publishing helper, copied into `tools/` so that it can be reused without changing the app code. It only operates when the running API reports normal, live `gathering` mode, the configured guild and database match, and campaign state is not stopped or complete. After midnight use the bot's normal commands or investigate the failure; this pre-launch helper intentionally refuses that phase.

With the normal production bot running and necessary permissions in `#countdown-to-2027`, open a second terminal:

```bash
cd ~/Downloads/kotobuki-activity
source .venv/bin/activate
python tools/kotobuki-publish.py
```

If you kept the original downloaded file rather than the repository helper, the equivalent is `python ~/Downloads/kotobuki-publish.py` from the project root. The helper imports the project's configuration, store and snapshot renderer. It checks the channel, bot ownership of any tracked message, state and statistics; it refuses ambiguous setup reservations. It creates one new announcement or edits the existing one, including the persistent `kotobuki:launch:v1` button. It requests confirmation:

```text
Ready to publish one new announcement in #countdown-to-2027 and activate daily updates.
Type LAUNCH to confirm: LAUNCH
```

On completion it returns the Discord message link and `Scheduling: running. Interaction counters were not changed.` The publisher exits; it does **not** host the Activity, operate the tunnel, or supervise the scheduler. Do not rerun it every time you restart the app. A successful scheduled update or button launch still requires the live bot to remain connected.

- HTTP 403: inspect explicit countdown channel permissions (View Channel, Send Messages, Embed Links, Attach Files, Read Message History). The helper releases a definite rejected-create claim; correct access and check the channel before trying again.
- Unknown/ambiguous delivery: inspect the channel before doing anything else. The helper leaves an uncertain reservation to prevent automatic duplicate sends. Use documented recovery only after confirming the old post or its absence. Do not manually clear claims to force a retry.
- If a public announcement is already working, leave it alone. The fallback is not a fix for stale frontend code or an unresponsive Activity button.

## Daily operation and restart

The scheduler checks approximately every minute, updating the single tracked announcement at the configured daily hour (from the campaign launch date) or on a phase change. It marks the scheduled campaign complete at the eternal phase. It does not need a separate cron job; the running Python process executes it. A paused or stopped scheduler does not itself stop hosting the Activity. No historical daily backfill is promised after downtime.

| Action | Use |
|---|---|
| Check scheduler and counts | `/kotobuki status` |
| Refresh existing image/announcement | `/kotobuki refresh` |
| Sync current member roster | `/kotobuki sync` |
| Pause scheduled updates temporarily | `/kotobuki pause` |
| Resume updates | `/kotobuki resume` |
| End scheduled updates | `/kotobuki stop` (terminal campaign state; not a routine restart command) |

### Restart the application without resetting the campaign

Press Ctrl+C in the terminal running Kotobuki. If the original terminal cannot be located, inspect the listener:

```bash
lsof -nP -iTCP:8000 -sTCP:LISTEN
```

Confirm that the listed PID is the intended Kotobuki Python process (don't terminate an unrelated service):

```bash
ps -p ACTUAL_PID -o pid,command
kill ACTUAL_PID
```

Replace `ACTUAL_PID` with the number from `lsof`. Once `lsof` returns no listener, restart:

```bash
cd ~/Downloads/kotobuki-activity
source .venv/bin/activate
KOTOBUKI_REHEARSAL=0 KOTOBUKI_TEST_OPEN=0 caffeinate -ims python -m kotobuki
```

Do **not** stop Cloudflare, delete the database, run `/kotobuki stop` or republish the announcement during an ordinary restart. Check the three HTTP endpoints, status and persistent entrance once the bot is back online. Users may need to reopen the Activity; their persistent interaction state is not reset.

### Refresh edited frontend assets

Save the edited assets, close and reopen the Activity. The web service serves the files from the project folder. If Discord still shows the old version but the origin is up to date, increment the query-string version of the affected asset in `kotobuki/web/index.html` (preserve the rest of the script tag):

```html
<script src="music.js?v=5" defer></script>
```

Use a new number/tag for the next edit, and similarly version `app.js`, `activity.js` or `style.css` if they have changed. The actual generated SDK needs a rebuild only after SDK source/dependency changes. Avoid unnecessary edits to unrelated files. The music filename `/sky-lofi.mp3?v=bounce1` need not change when only the text changes. `music.js` has separate `button.title` (tooltip) and `window.notify(...)` (playback toast). Update both if changing the title. Confirm the new code via the direct public origin and Discord proxy, then reopen the Activity. A Python restart alone does not necessarily invalidate a client/proxy cache.

## Troubleshooting

| Symptom | Likely issue / safe next action |
|---|---|
| `zsh: command not found: python` | From root, create a venv using `python3 -m venv .venv` if none exists; `source .venv/bin/activate`. Do not execute `venv/bin/activate` without `source`. |
| `Errno 48 ... address already in use` | The old server (or another service) occupies port 8000. Identify with `lsof`; stop only the intended process; do not start a duplicate. |
| `ValueError: Set guild ID, bot token ...` | Validate `.env` location, numeric application/guild IDs, secret length, saved file and stale exported shell variables. Don't post credentials. |
| `KOTOBUKI_PUBLIC_URL must be an origin` | Use `https://<public-host>` without path/query/credentials; do not paste a markdown link or channel URL. |
| `Database belongs to another guild` | Baseline DB and server ID disagree. Use a separate database path for the intended test/live guild; never delete the live file just to remove this error. |
| Discord 404 / 10004 `Unknown Guild` or 403 / 50001 `Missing Access` | Check installed server and ID, Bot/Applications Commands scopes, channel access/overwrites. A test ID is not a live guild ID. |
| No stars / sync failed | Check Server Members Intent and approvals, actual guild ID, successful full member enumeration; preserve the previous roster on a failed sync. |
| Discord 404 / 10062 `Unknown interaction` | Ensure one bot instance; Discord's interaction acknowledgement is time-limited. Check local log. If pre-launch slash publishing keeps failing and HTTP paths are healthy, use the one-shot terminal publishing fallback. It doesn't fix every button interaction. |
| Entrance button fails after restart | Confirm the bot's `setup_hook` still registers its persistent `Portal` view and that `KOTOBUKI_ACTIVITY=1`, correct guild and same custom ID are in use. Run `/kotobuki preview` for a fresh private entrance or try the Discord App Launcher. Report exact callback failure; do not republish a working tracked message or change the button ID without a migration. |
| Origin responds but Discord proxy returns 530/502 | Verify the tunnel points to port 8000 and the portal's root hostname mapping is current, then allow for DNS propagation. Check tunnel logs. |
| Tunnel says `connect: connection refused` | Python server isn't listening on the configured origin port; verify and restart Python, not the tunnel if it is still connected. |
| Cloudflare DNS/QUIC timeouts | Check network, DNS and outbound connectivity; HTTP/2 was used during testing. If recreation is necessary, update mapping and `.env` to the new quick-tunnel URL. |
| Activity displays old music title or old UI | Check both origin and proxy, locate the actual string in source, bump the relevant asset version and reopen the Activity. Quit/reload the client if needed; avoid deleting unrelated application data. |
| Discord profile images fail | Check the `/discord-cdn` mapping and legitimate avatar URL, app proxy and authentication. Do not expose the directory publicly to fix an image. |
| Buttons say wait until January 1 | Correct production behaviour before the target. For testing, use demo/rehearsal or the small test guild; verify the mode via `/api/config`. |
| No conversation starter after waving | Both members must be discoverable and have exchanged waves. Complete the next pending received wave first; new connections can surface after posting. Use demo simulation or rehearsal-only fixture for testing; never synthesize real user actions in production. |
| Conversation post HTTP 403 / 50001 | Verify configured channel ID and guild; grant explicit View Channel and Send Messages. Use the channel diagnostic. |
| Conversation post acknowledgement uncertain | Check the actual conversation channel before retrying. Do not manually remove reserved/uncertain rows. |
| Voice dependency warnings | Activity audio runs from the web page; Discord voice dependencies are not needed for this feature. |
| Announcement absent after deletion | Inspect the stored message reference. Pause scheduler if running and use `/kotobuki recover confirm_deleted:true` only after verifying the message was deleted or the reservation's outcome. If recovery concludes no message exists, set up and start again. |

> For troubleshooting, use the current terminal logs, a read-only configuration/status check and the smallest targeted change. Never turn off membership verification, enable production early unlock, or grant blanket Administrator access to work around an unrelated error.

## Repository hygiene

Use GitHub for versioned source and documentation, not as a Python runtime or storage for member data. Keep `.env`, `.venv/`, `data/`, `*.db`, `*.db-wal`, `*.db-shm`, `node_modules/`, built SDK output and private backups ignored. Track the dependency manifests, npm lockfile, tests, reusable helpers and licensed project assets.

Before committing this documentation package, check what is about to be included:

```bash
git status --short
git diff -- README.md README-OPERATIONS.md
# Review the docs, helper source and public preview. Do not stage secrets or databases.
git add README.md README-OPERATIONS.md tools/kotobuki-publish.py tools/kotobuki-testing.py docs/images/celestial-2027-preview.png
git diff --cached --stat
git commit -m "Document Kotobuki campaign and operator workflows"
git push
```

Do not use `git add .` without reviewing the files. If a credential was ever committed, rotate it; `.gitignore` does not remove tracked secrets or their Git history. Before moving a live campaign to new hosting, stop the old instance, take a consistent database backup, preserve the stable app secret and restore only to the same intended guild; verify one running bot and the same tracked message.

The guide documents the supplied source and observed campaign workflow. The standalone testing helper changes only rehearsal fixtures, the publisher is deliberately phase-limited, and neither is installed as a background service. Future changes to the runtime API or schema should be reflected in the helper contracts, documentation and tests before release.
