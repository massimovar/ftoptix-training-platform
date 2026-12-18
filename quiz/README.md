# FT Optix Training Quiz

This is the `quiz/` part of the FT Optix Training Platform repository; the
workbook lives in `../course/website` and is the source of the training knowledge.

Four self-paced daily quizzes with a shared, live leaderboard. The vanilla
HTML/JavaScript frontend and score API are served together by one Node process.
There are no npm runtime dependencies, build step, database, or login service.
The workbook is not needed to start this server.

## Folder Layout

```text
quiz/
|-- server/server.js      Node HTTP server: static files, score API, SSE
|-- runtime/              Browser files served at the site root
|   |-- index.html, quiz.html, leaderboard.html
|   |-- css/, js/, img/
|-- question-banks/       day1.json ... day4.json, served at /data/dayN.json
|-- tests/recovery.test.js
|-- package.json, package-lock.json
`-- start-quiz.bat        Windows launcher
```

Browser URLs are unchanged (`/quiz.html?day=1`, `/data/day1.json`). Only
`runtime/` and `question-banks/` are served; `server/`, `package.json` and the
tests are not reachable over HTTP.

How the parts fit together is described in [ARCHITECTURE.md](../docs/ARCHITECTURE.md);
the question-bank JSON format, scoring rules and how to add questions are in
[QUESTION_BANK_FORMAT.md](../docs/QUESTION_BANK_FORMAT.md).

## Prerequisites and Runtime Compatibility

- Node.js and npm on PATH; a browser with Fetch, EventSource and Web Storage.
- Verified on Windows with **Node v25.8.1 and npm 11.11.0**, including a clean
  source copy at a path containing spaces. Other operating systems were not run.
- **Supported Node version: not yet validated.** Node 25 is end-of-life, so the
  verified version is an isolated recovery baseline, not a supported deployment
  recommendation. Node 24 LTS validation is deferred to Priority 2. No `engines`
  range is declared from untested compatibility assumptions.
- Use only an isolated development environment or a trusted classroom network.
  Do not publish this prototype on the Internet or behind an unprotected
  loopback proxy. Supported-runtime validation is required before event reuse.

## Repository Status

This folder is part of the FT Optix Training Platform repository, published at
<https://github.com/massimovar/ftoptix-training-platform>. The current layout is in
[ARCHITECTURE.md](../docs/ARCHITECTURE.md).

## Install and Start

From the `quiz` directory of the repository in PowerShell:

```powershell
Set-Location '<repository>\quiz'
node --version
npm --version
npm ci
npm start
```

Replace `<repository>` with your checkout location.
`npm ci` verifies the supplied lockfile; there are no third-party packages to
install. `npm start` runs `node server/server.js` and stays in the foreground. Wait for
the printed Local URL before opening it. Keep this console/process running.
No generators, missing empty directories, `.env`, or Optix installation are
required.

The default TCP port is **8000**; the server listens on all IPv4 interfaces.
If that port is occupied, do not kill an unrelated process. An alternate port
was verified with this PowerShell configuration before `npm start`:

```powershell
$env:PORT = '18182'
npm start
```

Use the printed URL with that port. The environment setting lasts for the
current shell; use a new shell without `PORT` to return to the default. Port
values must be integers from 1 to 65535; port 0 is intentionally rejected.

The optional Windows `start-quiz.bat` resolves files beside itself and prints
the server's ready URLs; it no longer opens a hardcoded browser URL before
startup. It was tested from an unrelated working directory, including a
relocated path with spaces, on default and alternate ports.

## Local URLs and Workflow

| View | Default local URL |
| --- | --- |
| Day selection | <http://localhost:8000/> |
| Day 1 | <http://localhost:8000/quiz.html?day=1> |
| Day 2 | <http://localhost:8000/quiz.html?day=2> |
| Day 3 | <http://localhost:8000/quiz.html?day=3> |
| Day 4 | <http://localhost:8000/quiz.html?day=4> |
| Leaderboard | <http://localhost:8000/leaderboard.html> |
| Current scores (JSON) | <http://localhost:8000/api/scores> |

Open a daily quiz, enter a display name, answer the questions and finish.
The calculated result is local until the server acknowledges the submission.
Look for **Score recorded on the leaderboard.** A pending or unconfirmed
submission is not proof that the server stored it; a network failure can also
occur after acceptance, so there is no automatic retry that might duplicate it.
An already-open leaderboard receives new scores through Server-Sent Events.
Its badge reports Connecting, Live, or Disconnected; reconnection is automatic.

Run **one shared server** for the class. Participants use the trainer's
reachable LAN address with the same port, not `localhost` on their own device.
The trainer uses the loopback URL for reset/shutdown controls. Classroom Wi-Fi,
firewall access and a real second device still need a pre-event rehearsal.

## Shutdown and Score Lifetime

Use **Stop Server** on the index page from the server machine's loopback URL
and confirm, or press **Ctrl+C** in the server console. The loopback-only
`POST /api/shutdown` endpoint is also exercised by the automated checks.
The service must stay stopped once the command exits; tests check that its
port is free. Reset All Scores on the leaderboard clears every day's attempts.

**All scores exist only in process memory.** Shutdown, restart, crash or reset
loses them. Capture any needed results from `GET /api/scores` in a private
external record before stopping. There is no implemented restore/import path.
Do not put participant exports or secrets inside the served `runtime/` or
`question-banks/` folders; the static server serves their contents.

Grading and ranking are unchanged: 10/20/20/20 scored questions, one excluded
bonus per day, exact-set multi-choice with no partial credit, and rounded
percentages. Each submission remains a separate attempt, including retries.
Ranking is percentage descending then submission time ascending; All Days is
not cumulative scoring per participant. Display names are not authentication,
and scores are client-asserted rather than securely validated exam results.

## Automated Verification

From the quiz directory:

```powershell
npm test
```

The built-in Node test suite uses dedicated port **18180**, not the normal
application port, and synthetic scores. It refuses an occupied test port and
does not reset or stop an existing service. `TEST_PORT` can select a different
dedicated port; it cannot be 8000 or the configured application `PORT`.

Checks include server startup, all configured day pages and JSON banks, shared
assets, leaderboard loading, GET/POST scores, SSE initialization/live updates,
shutdown, relocation, expected empty scores after restart, invalid/occupied
ports, and score acknowledgement/failure/pending/retry states. Child processes
are cleaned up on failure and failures return a nonzero exit code. The script
never edits question banks and adds no testing dependency.

Four complete quizzes, review/retry, live updates in another browser page, day
filtering and SSE failure/reconnection were also rehearsed in the integrated
browser. Those browser checks are not a bundled browser automation dependency.

## Troubleshooting

| Symptom | Check |
| --- | --- |
| Node/npm command not found | Node and npm must be on PATH; reopen the console after installing tooling. No tooling installation was performed by recovery. |
| `npm ci` reports no lockfile | Run it inside `quiz/`, which contains `package.json` and `package-lock.json`. |
| Port already in use | Leave its owner alone; choose another `PORT` and use that printed URL. |
| Invalid port | Use an integer from 1 to 65535, not 0 or a hostname. |
| Questions load but score is unconfirmed | Check that the pages came from the running Node server and inspect the POST response; static hosting does not implement the API. |
| Leaderboard says Disconnected | Check the server console, URL and network. Root-level `/api/scores/stream` must reach the same server; it reconnects automatically. |
| Empty leaderboard after restart | Expected: there is no persistence or historical-results store. |
| No reset/shutdown button | Open the loopback URL on the server machine, not its LAN address. |
| Participant cannot connect | Use the trainer's LAN IP; check the chosen port, firewall and Wi-Fi isolation. |
| Test port occupied | Stop only your own previous test process or choose another dedicated `TEST_PORT`. |

Direct `file://` access, GitHub Pages, Python's static server, generic static
servers and VS Code Live Server **do not supply `/api/scores` or SSE**. Some
browsers can display questions directly from files; that is not a working
central quiz service. Host the quiz at the Node origin's root; merely placing
the files under another site's subpath does not route their root-relative APIs.
