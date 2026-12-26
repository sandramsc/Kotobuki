# Kotobuki — The Sky We Share

This project adapts Aether v2 rather than recreating the galaxy. It keeps the
countdown, magnetic Canvas, replayable convergence, privacy and SQLite data
model, scheduled announcement controller, and local preview. The new
Discord Activity adapter uses the Embedded App SDK rather than a browser
redirect. The live announcement opens the Activity via a persistent button.

## 1. Local demo (no Discord credentials)

Use the new project folder; leave aether-discord-v2 untouched. On your Mac:

```bash
cd ~/Downloads/kotobuki-activity
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp .env.example .env
python -m kotobuki
```

Open http://127.0.0.1:8000. With KOTOBUKI_DEMO=1 you can preview the
countdown and January 1 from the Campaign desk, using 2,000 simulated stars
and a separate local SQLite database. This mode doesn't require Node, a
tunnel, or a token. Python 3.9 syntax is supported; if your OS allows it a
supported Python release (3.12 or newer) is recommended for production.

## 2. Bundle the SDK (one-time, or after changing sdk-entry.js)

Stop the demo and use the same project folder. Node 24 and npm are suitable:

```bash
npm install
npm run build
```

Vite bundles the SDK to kotobuki/web/generated/discord-sdk.js. The Python
server serves that file. No Node web server is required in production. Keep
the generated package-lock.json for reproducibility on GitHub.

## 3. HTTPS development tunnel

Install cloudflared from its official download page if you don't have it:
https://developers.cloudflare.com/cloudflare-one/connections/connect-networks/downloads/
No Homebrew is required (official download options are available for macOS).
With the Python demo running on port 8000, in another terminal use:

```bash
cloudflared tunnel --url http://127.0.0.1:8000
```

The displayed trycloudflare.com hostname is temporary, public and meant
only for development. It changes when the tunnel restarts. Do not serve the
project root with a file server; the FastAPI app serves only specific assets
and APIs, not .env or SQLite.

In the Discord Developer Portal for Kotobuki, open Activities > URL Mappings:
- Prefix: /     Target: your-tunnel-host.trycloudflare.com (no scheme)
- Prefix: /discord-cdn     Target: cdn.discordapp.com
The second mapping lets avatars load inside Discord's resource proxy.
Under Activities > Settings turn on Enable Activities, then save. Check the
application's supported platforms; development can be tested on desktop first.

Official guides:
https://docs.discord.com/developers/activities/building-an-activity
https://docs.discord.com/developers/activities/development-guides/networking
https://docs.discord.com/developers/activities/how-activities-work

## 4. Connect your private test server

Stop the demo and standalone bot.py so only one bot process uses the token.
Edit the new .env using values from your existing setup:

```dotenv
KOTOBUKI_DEMO=0
KOTOBUKI_ACTIVITY=1
KOTOBUKI_PUBLIC_URL=https://your-tunnel-host.trycloudflare.com
KOTOBUKI_HOST=127.0.0.1
KOTOBUKI_PORT=8000
KOTOBUKI_DB=data/kotobuki.db
KOTOBUKI_TIMEZONE=Europe/Berlin
KOTOBUKI_GUILD_ID=YOUR_TEST_SERVER_ID
KOTOBUKI_DISCORD_TOKEN=YOUR_BOT_TOKEN
KOTOBUKI_CLIENT_ID=YOUR_APPLICATION_ID
KOTOBUKI_CLIENT_SECRET=YOUR_OAUTH2_CLIENT_SECRET
KOTOBUKI_SECRET=YOUR_OWN_RANDOM_SECRET
KOTOBUKI_ADMIN_IDS=
KOTOBUKI_DAILY_HOUR=9
KOTOBUKI_TEST_OPEN=0
KOTOBUKI_TEST_GUILD_ID=YOUR_TEST_SERVER_ID
```

Use the OAuth2 section for Client ID and Client Secret. These differ from
the bot token. Generate YOUR_OWN_RANDOM_SECRET locally:

```bash
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

Keep these secret values out of all screenshots, messages and GitHub.
Enable Server Members Intent; the bot's own permissions are View Channels,
Send Messages, Embed Links, Attach Files, Read Message History, and the
installation scopes bot and applications.commands. The bot doesn't need
Administrator. Campaign commands require server Administrator permission
or a configured admin ID; regular users can use the entrance.

Start the combined app:

```bash
python -m kotobuki
```

Use /kotobuki enter in the private test server to launch inside Discord.
Then /kotobuki setup (choose your existing test channel) creates one public
announcement with the launch button. /kotobuki preview is a private preview.
The persistent launch button is restored when the bot restarts. The live bot
must be running for this button to work.

Before midnight the default real test experience is locked, including the
server-side API; the rotating galaxy/countdown remains available. To test
real profiles and interactions before January 1, STOP the combined app and
set KOTOBUKI_TEST_OPEN=1 only for this explicitly identified private test
guild. Startup verifies the configured guild has fewer than 25 members and
uses a separate -test.db database. Restart and reopen the Activity. Return
to KOTOBUKI_TEST_OPEN=0 after testing. Never use early unlock on BPD.

From January 1, the app automatically starts Discord authorization and authentication through
the SDK, and the Python API verifies community membership using Discord's
own API. The browser never receives your token or client secret. App sessions
are kept in memory in the iframe and hashed in SQLite. An app restart or
reopening the Activity may require signing in again; stars, waves,
connections and counts remain in the database.

## 5. Campaign controls

- /kotobuki enter — open the Activity
- /kotobuki setup — post one permanent message (administrator)
- /kotobuki preview — private Gathering or New Year's announcement preview
- /kotobuki sync — synchronise eligible human community members
- /kotobuki start — enable automatic updates
- /kotobuki pause / resume / stop — control the scheduler
- /kotobuki refresh — edit the announcement without sending a new message
- /kotobuki status — inspect state and totals
- /kotobuki recover — recover a confirmed missing announcement

The campaign defaults to Europe/Berlin midnight on January 1, 2027, ends
scheduled updates January 8, and remains interactive afterwards. Ordinary
users cannot preview or change the campaign clock. Before midnight, every eligible human
member is represented by an anonymous star; a verified member can discover their own
avatar, find other members without opting in, awaken, and exchange one wave/light per
member. Profiles are discoverable by default inside the authenticated guild; members may choose to remain private. Reciprocal waves establish connections. All production updates
persist in SQLite. The real directory count follows actual eligible members,
so your small test server will have far fewer stars than demo mode.
No mass messages, unsolicited DMs or extra channels.

Replace kotobuki/assets/logo.png with the official BPD logo; the convergence
uses BPD text until the logo is supplied.

## 6. Production readiness

Unverified Activities are for team members or testers in servers smaller
than 25 members. Obtain Discord verification and confirm the Activity works
on the target platforms before using it in BPD. Switch configuration to
BPD only after private testing and turn off KOTOBUKI_TEST_OPEN. Keep the
test and production databases separate. Use a persistent public HTTPS
tunnel (not the random quick tunnel) for the actual campaign. Disable
public discovery if not wanted and enforce guild membership, as the code
does. Prepare accurate privacy/terms documentation and confirm Discord's
verification and members-intent requirements.

The Activity's inner web app still requires a reachable Python server; only
the user-facing experience is inside Discord. Use caffeinate on a Mac
connected to power if desired, but it doesn't supervise crashes, restarts or
network outages:

```bash
caffeinate -is python -m kotobuki
```

Run the tunnel independently. Don't close the terminal or let the Mac
sleep. Back up the SQLite database consistently using SQLite's backup API
or while the app is stopped. Keep .env, data/, .venv and node_modules out
of GitHub. GitHub is source hosting; do not publish secrets or user data.

## 7. Verification and limitations

Run:
```bash
python -m unittest discover -s tests -v
node tests/frontend.cjs
npm run build
```

Mocked OAuth, member validation, activity lock, database persistence, and
existing frontend simulation tests are included. Live Discord launch,
proxy behaviour and token exchange need verification in your private
server. The embedded SDK build command must be run wherever the npm
dependencies are installed. The original source is left untouched;
no existing demo data is migrated automatically.


### Soundtrack

Midnight Bounce — an AI-generated instrumental created
with OpenAI Sound for The Sky We Share,
Black Python Devs' 2027 New Year campaign.

## Private launch rehearsal
With the production guild configured and KOTOBUKI_TEST_OPEN=0, stop the
running app and run `KOTOBUKI_REHEARSAL=1 python -m kotobuki`.
Only configured operators can authenticate by default. To include trusted
existing guild members, optionally add KOTOBUKI_REHEARSAL_TESTERS as a
comma-separated list of their user IDs for that command; this does not
grant bot administration. Rehearsal uses a separate -rehearsal.db file.
The January 1 view temporarily replaces the public countdown, but other
users cannot authenticate or retrieve member profiles. Do not rehearse
while the public campaign is open. Stop rehearsal and run the normal
`python -m kotobuki` command to restore the countdown and live database.
No rehearsal interactions are copied back. Keep the roster, profiles and
database private and communicate the in-guild default discovery policy.
# Kotobuki
