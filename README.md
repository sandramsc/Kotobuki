<div align="center">

<h1 align="center">Kotobuki</h1>

<p align="center"><strong>The Sky We Share</strong></p>

<p align="center">
  <img width="308" height="333" alt="Screenshot 2026-12-26 at 22 39 51" src="https://github.com/user-attachments/assets/65be8416-be9a-41a3-acf9-36909b71f598" />
</p>

<p align="center">
  <strong>An interactive New Year experience celebrating every light in the
  <a href="https://blackpythondevs.com">Black Python Devs</a> community.</strong>
</p>

[![Python](https://img.shields.io/badge/Python-3.12%20recommended-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![discord.py](https://img.shields.io/badge/discord.py-2.6%2B-5865F2?logo=discord&logoColor=white)](https://discordpy.readthedocs.io/)
[![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![SQLite](https://img.shields.io/badge/SQLite-003B57?logo=sqlite&logoColor=white)](https://www.sqlite.org/)
[![Pillow](https://img.shields.io/badge/Pillow-image%20rendering-8A6D46)](https://pillow.readthedocs.io/)
[![Discord Activity](https://img.shields.io/badge/Discord-Embedded%20Activity-5865F2?logo=discord&logoColor=white)](https://docs.discord.com/developers/activities/overview)
[![PRs Welcome](https://img.shields.io/badge/PRs-welcome-brightgreen.svg)](#contributing)
[![Black Python Devs](https://img.shields.io/badge/community-Black%20Python%20Devs-8A2BE2)](https://blackpythondevs.com/)

*Every light is someone. Every connection, a possibility.*

[Developer & operator guide](README-OPERATIONS.md) · [Getting started](#getting-started) · [Commands](#commands)

</div>

---

## Who is Kotobuki?

Kotobuki turns a Discord channel into a doorway to a living galaxy. Every eligible community member is represented by a star, whether they have been part of Black Python Devs for years or have only just arrived. No introductions, location details, written resolutions or public participation are required to belong to the sky.

Created for the transition into 2027, **The Sky We Share** begins as a rotating New Year countdown. At midnight in the campaign's configured time zone, the sky becomes an interactive space where members can find their own star, discover another member, exchange a wave or light, and turn a mutual connection into a real conversation in Discord.

The project is a Discord bot **and** an embedded Activity. The experience opens inside Discord; a locally hosted Python web service supplies the interactive page and its APIs. The campaign was prepared against a real directory of 1,226 eligible stars; that count is dynamic, not a hard-coded community size. The illustration above is a simulated design preview, not live campaign statistics.

---

## Features

### The Gathering · Before midnight

- A single reusable campaign announcement in `#countdown-to-2027` with an **Enter the Kotobuki universe** button.
- An animated, rotating galaxy and a live countdown to 1 January 2027.
- Each eligible non-bot, non-pending member has a stable star; no country or flag is needed.
- Profile discovery, social actions and identity-based features are locked until midnight, including at the server API level.
- A friendly countdown message when a member tries to interact too early.
- No mass mentions, scheduled individual invitations or unsolicited direct messages.

### The Eternal Sky · A new chapter

| Interaction | What it does |
|---|---|
| Find my star | Locate your star and see your Discord identity and private interaction statistics |
| Awaken my star | Illuminate your own light in the shared sky |
| Discover a star | Meet another member by exploring the galaxy |
| Search the sky | Find a discoverable member by name, handle or star number |
| Wave / send light | A simple way to acknowledge another visible member; one of each per directed pair |
| Experience the convergence | Replay the cinematic New Year sequence from the centre control |
| Keep my identity private | Hide identifying profile details from other participants while retaining a star |

Move the pointer across the galaxy to attract nearby stars into temporary clusters. Click or tap a star to discover it after the unlock. Zoom, pause the animation or toggle the optional soundtrack to explore at your own pace. The soundtrack is **Midnight Bounce · Groovin’ into ’27**, with playback controlled by each visitor.

During the convergence, lights gather into **2027**, reshape into the community's branding and then return to the sky. The official community logo can be supplied as `kotobuki/assets/logo.png`; otherwise the animation falls back to BPD lettering.

> Some of us arrived years ago.  
> Some of us only just found our way here.  
> Some shine loudly. Others shine quietly.  
> But every light belongs to this sky.  
> **Happy New Year, Black Python Devs.**

### When Stars Align

A wave is an invitation to connect, not a requirement to write a message. When two discoverable members wave to each other, Kotobuki creates a reciprocal connection and offers a conversation starter drawn from a curated prompt bank.

- Received waves are surfaced one at a time; a successfully shared starter clears that pending item to make room for the next.
- Each reciprocal pair has a persistent prompt and can share it to Discord only once.
- Members select **Take conversation to Discord** to publish their question in `#kotobuki-converse`. The card explains the attribution and notification behaviour before sharing.
- Both participants can be named if the partner's wave supplied the appropriate sharing notice and consent. The original wave sender may receive one notification if the campaign enables it and the sender consented. Older or non-consenting waves do not identify their partner publicly.
- Conversation questions are addressed to the connected pair, encouraging them to start a genuine discussion. No responses need to be written in the Activity itself.
- A channel-wide throttle limits bursts of starter posts. Ambiguous sends are not blindly retried.

An illustrative question (the names below are fictional):

> ✦ **Our stars aligned via Kotobuki!**
>
> @Amara waved to @Nia, who brought their connection to Discord.
>
> **What's a project you've been keeping in the someday folder?**
>
> Over to you two! ✧

### Community statistics & daily snapshots

| Statistic | Meaning |
|---|---|
| Stars in our universe | Eligible active members, not everyone who has visited |
| Stars awakened | Members who have awakened their star |
| Unexpected encounters | Unique unordered pairs of discovered stars |
| Light exchanged | Combined wave and light actions |
| New connections | Unique pairs with reciprocal waves |

The bot edits the original announcement with a rendered sky snapshot; it does not post a new announcement every day. Statistics, identities, campaign controls and connection state persist in SQLite across restarts. The campaign UI displays aggregate statistics; individual received-interaction details are private to the signed-in member, rather than a public leaderboard.

### Campaign timeline

| Phase | Default campaign time (Europe/Berlin) | Behaviour |
|---|---|---|
| The Gathering | Before 1 January 2027, 00:00 | Countdown and animated sky; social actions locked |
| Scheduled announcement updates | From 28 December 2026, following explicit activation | Daily updates at 09:00 by default, plus phase changes |
| The Living Sky | 1–7 January 2027 | Convergence replay and all member interactions available |
| The Eternal Sky | From 8 January 2027 | Final scheduled phase update; scheduler completes, Activity stays interactive while hosted |

These are time-zone-aware campaign dates in `kotobuki/config.py`, not recurring annual dates. Future campaigns require an intentional date/configuration and database change.

---

## Commands

### Community interactions

Members enter using the announcement button and use the controls inside the Activity. They do not need an administrator command or a separate registration form. Discord may display its own initial authorization prompt when the member uses identity-based features; Kotobuki verifies membership through Discord rather than requesting a second standalone login inside the Activity.

### Administration

| Command | Description |
|---|---|
| `/kotobuki enter` | Post an entrance button in the current channel |
| `/kotobuki setup channel:` | Create one tracked campaign announcement; scheduling initially idle |
| `/kotobuki status` | Privately report scheduler state, phase, totals, last update and time zone |
| `/kotobuki sync` | Refresh the eligible member directory |
| `/kotobuki start` | Activate automatic announcement updates |
| `/kotobuki pause` | Pause scheduled announcement updates |
| `/kotobuki resume` | Resume a paused campaign |
| `/kotobuki stop` | End scheduling for the current campaign |
| `/kotobuki refresh` | Update the tracked message and snapshot without a new announcement or ping |
| `/kotobuki recover confirm_deleted:` | Carefully recover a missing announcement reference, after confirming the state and pausing scheduling |

### Testing

| Command / mode | Description |
|---|---|
| `/kotobuki preview phase:` | Privately preview the Gathering or New Year's announcement (does not change live time) |
| Local demo | 2,000 simulated stars and a campaign desk without Discord credentials |
| Private test-server early unlock | Real test accounts in an explicitly configured small test server |
| Operator rehearsal | Preview the unlocked Activity with an isolated rehearsal database |

Management commands are scoped to the configured guild and require server administrator permission or a configured operator ID. The bot itself does not need Administrator permission. A preview announcement's entrance opens the current Activity phase; previewing a New Year's image does not unlock production interactions.

---

## Getting Started

### Prerequisites

- [Python 3.12](https://www.python.org/downloads/) recommended; the campaign was also run using Python 3.9.6 with compatible dependency versions. Python 3.9 is no longer recommended for new deployments.
- [Node.js](https://nodejs.org/) 22.12+ or 24, and npm, for the one-time Embedded App SDK bundle.
- Optional [Cloudflare Tunnel](https://developers.cloudflare.com/tunnel/) for a publicly reachable HTTPS origin when running inside Discord.
- A Discord application and permission to install and configure it in a test server if connecting to Discord.
- SQLite is included with Python; no separate database server is required.

### 1. Get the project

Clone the repository or download and extract the source. Work from the repository root, not inside `kotobuki/`.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp -n .env.example .env
```

On Windows PowerShell, activate with `.venv\Scripts\Activate.ps1`.

### 2. Try the local demo

Use a separate local database and credentials-free mode:

```bash
KOTOBUKI_DEMO=1 KOTOBUKI_ACTIVITY=0 KOTOBUKI_TEST_OPEN=0 KOTOBUKI_REHEARSAL=0 KOTOBUKI_DB=data/kotobuki-local.db python -m kotobuki
```

Open [http://127.0.0.1:8000](http://127.0.0.1:8000). If using the default portable demo UI, the Campaign desk previews both sides of midnight. The demo supports a simulated wave back and cannot deliver real Discord messages. It uses a `-demo.db` file. Do not direct a public tunnel at your testing server.

### 3. Run inside Discord

Bundle the Discord Embedded App SDK after installing npm dependencies:

```bash
npm ci
npm run build
```

If a new checkout does not yet include `package-lock.json`, run `npm install` once instead and commit the lockfile. Node is used for building the SDK; it is not a second production web server.

Configure `.env`, the Discord application, the URL mappings and the channel permissions following the [developer & operator guide](README-OPERATIONS.md#discord-activity-setup). Then, with the correct configuration:

```bash
python -m kotobuki
```

The Python process hosts the site and connects to Discord's Gateway. A separate HTTPS tunnel enables Discord to load the page. For production on macOS, keep the Mac awake, maintain a single bot instance and monitor the connection.

### 4. Launch the live campaign

Test privately first. With the production database configured, rehearsal and early unlock disabled, use `/kotobuki setup` followed by `/kotobuki start`. If Discord's slash commands time out before launch, the [terminal publishing procedure](README-OPERATIONS.md#terminal-publishing-fallback) creates or refreshes the tracked announcement through the bot REST API. It is not a replacement for the running application.

---

## Project Structure

```text
Kotobuki/
├── .env.example                 # Public configuration template (no secrets)
├── requirements.txt             # Python dependencies
├── package.json                 # SDK build dependencies
├── package-lock.json            # npm lockfile, when generated
├── sdk-entry.js                 # SDK entry point
├── vite.config.mjs               # Bundle configuration
├── kotobuki/
│   ├── __main__.py               # Combined FastAPI + Discord process
│   ├── bot.py                    # Persistent entrance, commands, scheduler
│   ├── config.py                 # Environment and campaign phases
│   ├── api.py                    # Web assets, Discord authentication, action API
│   ├── store.py                  # SQLite persistence and transactions
│   ├── converse.py               # Prompts, consent, claims and posting
│   ├── art.py                    # Pillow sky snapshots
│   ├── assets/                   # Optional logo and licensed fonts
│   └── web/
│       ├── index.html             # Countdown and galaxy interface
│       ├── style.css
│       ├── app.js                 # Canvas animation and member interactions
│       ├── activity.js            # Discord SDK bridge
│       ├── config.js              # Local demo configuration
│       ├── music.js               # Playback controls (soundtrack update)
│       └── generated/             # Built SDK, ignored by Git
├── data/                          # Local SQLite files, ignored by Git
├── tests/                         # Offline/mocked backend and frontend tests
├── tools/                         # Optional standalone operator helpers
│   ├── kotobuki-publish.py
│   └── kotobuki-testing.py
├── docs/images/                   # Documentation-only artwork
├── .github/workflows/ci.yml       # CI build and tests
├── README.md
└── README-OPERATIONS.md
```

The exact local soundtrack asset path can be checked in `music.js` and the asset route in `api.py`. Configuration and databases are not part of the public distribution.

---

## Database Schema & Member Privacy

| Table | Purpose |
|---|---|
| `settings` | Guild identity, announcement references, scheduler state and last update |
| `members`, `hidden_profiles` | Persistent star identity, active/discoverable status, member profile and awaken/visit flags, opt-outs |
| `discoveries` | Unique member-to-member discoveries |
| `waves`, `lights` | Unique directed social actions; reciprocal waves establish connections |
| `conversation_starts` | One persistent prompt and delivery record per reciprocal pair |
| `conversation_wave_consent` | Per-wave permission to attribute and optionally notify the partner |
| `sessions`, `oauth_states` | Expiring, hashed session tokens and OAuth transaction state |
| `rate` | Action rate limiting |
| `snapshots` | Daily artwork and aggregate statistics |
| `constellations` | Legacy schema retained for compatibility; no manual constellation form is presented |

The live directory stores eligible members' Discord IDs, display names, handles and avatar URLs. Profiles are discoverable by default **inside the authenticated community**; members can keep their identity private. Public countdown data and snapshots do not expose the directory. The choice to share a conversation is explicit.

SQLite uniqueness constraints, transactions, claim-before-send handling and guild-bound databases help prevent duplicate actions or duplicate conversation messages. Discord authentication is required for live identity-based actions; client secrets and bot tokens remain server-side. The application does not need access to message content or direct messages.

Never commit `.env`, live SQLite files, session material, member information or backups. Agree on a retention policy with community maintainers, and communicate the discovery and sharing behaviour to members before opening the campaign. Do not treat private in-Activity information as end-to-end encrypted.

---

## Testing & Deployment

```bash
python -m unittest discover -s tests -v
node tests/frontend.cjs
npm run build
```

The repository includes offline and mocked tests for OAuth, membership verification, phase locking, database consistency, conversations and frontend simulation. A real Discord launch, avatar rendering, browser caching and post permissions require an additional private-server smoke test. See the [operator guide](README-OPERATIONS.md) for a one-person rehearsal, a safe simulated wave, recovery after slash-command timeouts, SQLite backups and the launch checklist.

GitHub hosts the source code, not the continuously running Python application. A locally hosted campaign needs a working public HTTPS route, the bot process and a persistent SQLite database. A temporary tunnel is suitable for development but has no uptime guarantee; use a named tunnel and authorised domain or another suitable hosting solution for reliable production.

---

## Contributing

Contributions and creative ideas are welcome. Open an issue or discuss significant changes with the maintainers before implementation.

- Keep the experience warm, inclusive and optional; no public ranking of members.
- Preserve the countdown lock, consent, discoverability controls and one-message campaign design.
- Test with simulated identities or approved private testers; never mix rehearsal and live data.
- Do not introduce mass mentions, automatic unsolicited messages or unapproved data collection.
- Keep the existing visual identity and responsive experience consistent.
- Run the offline suite and test the embedded Activity before opening a pull request.
- Do not include production credentials, real member records or unlicensed media in contributions.

---

## Authors

| Name | Link |
|---|---|
| Sandra Ashipala | [LinkedIn](https://www.linkedin.com/in/sandraashipala/) |

Built for the Black Python Devs Welcome Team.

### Credits

- **Midnight Bounce · Groovin’ into ’27** — AI-assisted soundtrack created for The Sky We Share.
- discord.py, FastAPI, SQLite, Pillow and the Discord Embedded App SDK power the experience.
- Use only community-approved branding, licensed fonts and audio assets that are cleared for redistribution.

## License

See the repository's `LICENSE` file, if supplied, for the applicable terms. The documentation does not assign a new licence to the code, community logo or soundtrack.

---

<div align="center">

Built with care for the <a href="https://blackpythondevs.com">Black Python Devs</a> community. 🐍✨

*Every light belongs to this sky.*

</div>
