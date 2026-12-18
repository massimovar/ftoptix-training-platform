# Architecture

How the FT Optix Training Platform is built and how its parts fit together. For what is published see [PUBLISHING_AND_CONTENT_VISIBILITY.md](PUBLISHING_AND_CONTENT_VISIBILITY.md).

Audience: trainers who run events, developers who change the code, and contributors who add content.

## 1. Purpose

The FT Optix Training Platform delivers a FactoryTalk Optix training course and checks what participants learned:

- the **workbook** is the participant course: 42 chapters and 238 CSV topics across three tiers, plus optional exercises and a component reference;
- the **quiz** is a self-paced quiz for each training day with a shared, live leaderboard.

The workbook is the source of knowledge, and the quiz consumes that knowledge. The platform started as the Prague training of May 2026 and is meant to be reusable for other courses; see section 6.

## 2. High-Level Architecture

```text
   +-------------------------------+
   | Workbook (course/website/)    |   Source of knowledge. Static HTML.
   | 42 chapters, 238 topics       |   Published to GitHub Pages.
   +---------------+---------------+
                   |  authoring (manual today)
                   v
   +-------------------------------+
   | Question banks                |   quiz/question-banks/day1..day4.json
   | questions, answers, bonus     |   Authored by hand from the workbook.
   +---------------+---------------+
                   |  read at /data/dayN.json
                   v
   +-------------------------------+
   | Quiz runtime (browser)        |   quiz/runtime/: index, quiz, leaderboard
   | asks, grades, shows review    |   Grading happens in the browser.
   +---------------+---------------+
                   |  POST /api/scores
                   v
   +-------------------------------+
   | Quiz server (Node)            |   quiz/server/server.js
   | stores scores, broadcasts     |   Scores live in memory only.
   +---------------+---------------+
                   |  Server-Sent Events
                   v
   +-------------------------------+
   | Leaderboard (browser)         |   quiz/runtime/leaderboard.html
   | ranks and shows attempts      |   Ranking happens in the browser.
   +-------------------------------+
```

The first arrow is editorial: question banks are written by people who know the workbook. **No code reads the workbook to produce questions today.** Automating that step is the first phase of the roadmap (section 6). Everything below the question banks is implemented.

## 3. Responsibilities

### Workbook

- Contains generated semantic slides, a tier catalog with metadata search, prerequisite dialogs, and topic navigation.
- Reads entirely from static files, including direct `file:` access. No runtime fetch, frontend framework, CDN, backend or persistent learning-progress state is required.
- Is generated from a strict CSV snapshot and English HTML fragments by standard-library Python. Common page functions keep the shell in one place; no extra template framework is needed.
- Is bilingual. Italian fragments must mirror the English structure element by element (the build rejects any drift); interface strings come from `course/authoring/it/strings.json`. Italian pages are generated under `it/`, and every page header links to its counterpart in the other language, keeping the current slide.
- Has stable `chNN-tNN-sNN` anchors. The build rejects chapters whose topics differ from the CSV in number or order.
- Public search reads only chapter and topic metadata (`course-data.js`), never slide bodies.
- Is the **only** part published to GitHub Pages (see the Pages deployment boundary below).
- Has no runtime connection to the quiz. The published workbook cannot start or reach it.

### Quiz runtime (browser files)

- Shows the day menu, the quiz and the leaderboard from `quiz/runtime/`.
- Loads a day's questions, collects answers, **grades them**, shows the result and a review with explanations, and submits the score.
- Leaderboard ranks attempts and computes statistics on the receiving browser.
- Needs the Node server; its pages and API are root-relative, so static hosting cannot record scores. Opened from `file://` the browser may or may not load the questions, but the score API is never reachable.

### Quiz server

- A single Node process using only built-in modules; no npm packages and no database.
- Serves `quiz/runtime/` at the site root and `quiz/question-banks/` at `/data/`. Nothing else is reachable (not `server/`, not `package.json`, not the tests).
- Accepts attempts, keeps them **in memory**, and broadcasts each new attempt to open leaderboards.
- Exposes administrator actions (reset scores, shut down) only to connections from the same machine.
- Does not check answers, identify participants or persist anything. Scores are asserted by the browser.

| Endpoint | Purpose |
| --- | --- |
| `GET /`, static paths | Browser files from `runtime/` |
| `GET /data/dayN.json` | Question bank from `question-banks/` |
| `POST /api/scores` | Record an attempt: `player`, `day`, `score`, `total`; the server adds `percent` and `timestamp` and answers `201` |
| `GET /api/scores` | All attempts as JSON |
| `GET /api/scores/stream` | Server-Sent Events: `init` (all attempts), `new-score`, `reset` |
| `DELETE /api/scores` | Clear all attempts (same machine only) |
| `POST /api/shutdown` | Stop the server (same machine only) |
| `GET /api/is-admin` | Whether the caller is on the same machine |

### Question banks

- Four JSON files, one per training day, in `quiz/question-banks/`.
- They are content, not code: adding or changing a question needs no rebuild. The format is specified in [QUESTION_BANK_FORMAT.md](QUESTION_BANK_FORMAT.md).
- They contain the answers and explanations, and the browser receives them, so they are not secret.

### Pages deployment boundary

[.github/workflows/pages.yml](../.github/workflows/pages.yml) checks the course and uploads only `course/website/`. Author sources, quiz and tools are not deployed. Some private local files are also git-ignored. The quiz needs a Node server, so **static hosting cannot provide it**. See [PUBLISHING_AND_CONTENT_VISIBILITY.md](PUBLISHING_AND_CONTENT_VISIBILITY.md).

## 4. Repository Layout

```text
ftoptix-training/
|-- course/          The training course, from source to published site
|   |-- authoring/       WRITTEN BY HAND, edit only here: CSV snapshot and source registries
|   |   |-- en/chapters/    chapter fragments (English)
|   |   |-- it/             Italian chapter fragments (chapters/) and interface strings (strings.json)
|   |   `-- site/           copied as is into website/: styles, scripts, logo, exercises (EN and IT), component reference
|   `-- website/         GENERATED, never edit: the only folder deployed to GitHub Pages
|-- quiz/            Quiz and leaderboard application (Node, no runtime dependencies)
|   |-- server/          HTTP server: static files, score API, live updates
|   |-- runtime/         browser files served at the site root
|   |-- question-banks/  day1.json ... day4.json, served at /data/dayN.json
|   `-- tests/
|-- tools/           Generators, launchers and checks
|   |-- workbook/        course builder, tests and publishing checks
|   |-- quiz/            question-bank curation script
|   `-- wayground/       trainer-only: answer key, spreadsheets, generator
|-- docs/            Contributor documentation, vision and planned work
|-- SKILL/           Rules (SKILL.md) and progress (status.md) of the course realignment
|-- internal/        Maintainer-only history (git-ignored, local only)
`-- .github/workflows/   GitHub Pages deployment
```

Only `course/website/` is published. `tools/wayground/` is trainer-only delivery material; the local answer key is git-ignored. Files tracked in a public repository remain publicly readable even outside Pages.

### Where new files belong

- **Anything in the course:** `course/authoring/`. Chapters go in `en/chapters/` and its Italian twin `it/chapters/`; styles, scripts, images and hand-written pages go in `site/`. Then run the build. Keep it free of answers, solution files and anything trainer-only, because the result is published.
- **`course/website/`:** nothing. The build writes all of it, and `--check` reports any other file found there.
- **Quiz questions:** `quiz/question-banks/` (not secret: the server sends them to browsers).
- **Trainer-only material:** `tools/wayground/` or a new folder outside `course/`.
- **A script that generates or checks content:** `tools/<area>/`. Derive paths from the script's own location, not from a drive letter.
- **Documentation:** `docs/`, or a README beside the component.
- **Plans and visions:** [docs/TRAINING_PLATFORM_VISION.md](TRAINING_PLATFORM_VISION.md).

### Conventions

- **Line endings** are set by [.gitattributes](../.gitattributes): LF in the repository; CRLF in the working tree only for `.bat` and `.ps1`. `.xlsx` files are binary.
- **Ignored files** are listed in [.gitignore](../.gitignore), including private local `ANSWER_KEY.md` and `internal/`.
- **Relative links** between documents, so the repository works from any checkout location.
- **Versioned generated files:** all of `course/website/`, so a checkout is readable without building; also the pre-existing component data and Wayground spreadsheets.

### Checks

Run from the repository root:

```powershell
python .\tools\workbook\build_course.py --check
node .\tools\workbook\verify_workbook.js
```

The root README lists Python, Node and Playwright checks. `verify_workbook.js` has no package dependencies and exits non-zero on any failure, including the pre-existing missing local answer key. Quiz tests are separate.

## 5. Data Flow

How a participant uses the system during an event:

1. **Read.** The participant reads the workbook, from GitHub Pages or from a local copy. This is independent of the quiz.
2. **Open the quiz.** The trainer runs one Node server on a reachable machine; participants open its address, not `localhost` on their own device.
3. **Choose a day.** `index.html` links to `quiz.html?day=1` to `day=4`.
4. **Enter a name.** It is kept in the browser's session storage; there is no login.
5. **Answer.** The browser fetches `/data/dayN.json` and keeps the answers in memory. Reloading the page loses them.
6. **Finish.** The browser grades the attempt: one point per non-bonus question, bonus questions excluded, no partial credit. It shows the percentage and a review with explanations.
7. **Submit.** The browser posts `player`, `day`, `score` and `total` to `/api/scores`. The result screen says whether the server confirmed the attempt.
8. **Store and broadcast.** The server appends the attempt to its in-memory list and sends it to every open leaderboard.
9. **Rank.** Each leaderboard sorts attempts by percentage, then by earlier submission time, and shows statistics. Every attempt is a separate row, including retries.
10. **Stop.** The trainer stops the server from the same machine. **All scores are lost**; capture them from `/api/scores` first if needed.

```text
Participant browser                     Quiz server                  Leaderboard browser
-------------------                     -----------                  -------------------
GET quiz.html ------------------------>
GET /data/day1.json ------------------>
  (answers, grading in browser)
POST /api/scores {player,day,score,total}
                                        append to memory
                                        201 {ok, entry} ---------->  (confirmation shown)
                                        SSE new-score ------------------------------>  re-rank, redraw
```

## 6. Constraints to Know

- **Trusted classroom network.** There is no authentication, scores are client-asserted and the question banks are visible to participants. Do not expose the server publicly or behind an unprotected proxy.
- **No persistence.** A restart or reset loses all scores.
- **One process.** Several server instances do not share scores.
- **Same-machine administration.** Reset and shutdown work only from the server's own machine; the check is not suitable behind a reverse proxy.
- **Day range is fixed.** Days 1 to 4 are written into the runtime; see [QUESTION_BANK_FORMAT.md](QUESTION_BANK_FORMAT.md), section 7.

Quiz limits and operation are covered in [quiz/README.md](../quiz/README.md).

## 7. Future Architecture

Planned directions (generating questions from the workbook, analytics, final exam, certificates and AI-assisted authoring) are described in [TRAINING_PLATFORM_VISION.md](TRAINING_PLATFORM_VISION.md) and are not repeated here. None of them is implemented. This document describes the system as it is; update it when a roadmap item ships.
