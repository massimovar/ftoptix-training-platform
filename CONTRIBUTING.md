# Contributing

Thank you for helping improve the FT Optix Training Platform. This guide is short on purpose: it tells you where things are, what to check before you ask for a review, and where each kind of document belongs.

## Purpose

The platform teaches FactoryTalk Optix with an HTML **workbook** and checks learning with a **quiz** and live leaderboard. Contributors are trainers, developers and reviewers. You do not need to be a developer to improve the workbook or the questions.

Read first: [README.md](README.md) for what the platform is and how to run it, and [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for how the parts fit.

## Repository Structure

Folder layout and "where does a new file go" rules: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md), section 4. What is public and what is trainer-only: [docs/PUBLISHING_AND_CONTENT_VISIBILITY.md](docs/PUBLISHING_AND_CONTENT_VISIBILITY.md).

## Typical Contributions

### Fix a quiz bug

1. Reproduce it with the quiz running (`npm start` in `quiz/`; see [quiz/README.md](quiz/README.md)).
2. Fix it in `quiz/runtime/` (browser) or `quiz/server/` (server).
3. Do not change scoring rules without agreement; they are specified in [docs/QUESTION_BANK_FORMAT.md](docs/QUESTION_BANK_FORMAT.md), section 6.
4. Run the quiz tests. Add a test for the bug when the existing suite can express it.

### Add or change quiz questions

Edit the JSON in `quiz/question-banks/` following [docs/QUESTION_BANK_FORMAT.md](docs/QUESTION_BANK_FORMAT.md). Run the check in its section 8. The tests pin the current question counts, so changing the number of questions needs the expected numbers in `quiz/tests/recovery.test.js` updated in the same change.

### Improve the slide course

The supplied CSV is the authority. Its byte-identical tracked snapshot is `course\authoring\curriculum.csv`; chapters and topics cannot be added, removed, merged or reordered independently. Repeated topic names are distinct topics. The supplied half-hour durations are curriculum metadata, not a guarantee of actual delivery time.

1. Edit the relevant `course\authoring\en\chapters\chNN.html` fragment.
2. Keep exactly one `section[data-topic="chNN-tNN"]` per CSV topic, in order. Supply `data-title`, `data-objective`, `data-kind` (`concept` or `practice`) and registered `data-sources`.
3. Use one clear idea per `article.slide`, with sequential `chNN-tNN-sNN` IDs, an `h2`, a concise `p.claim` explanation and a memorable takeaway. Split dense topics rather than shrinking text. Account for each CSV semicolon subpoint in the slides. The builder makes the topic `data-title` the slide heading and side-menu item (with a part badge when the topic spans several slides) and renders the `h2` as its subtitle, so keep the two complementary. A `data-title` on an `article.slide` overrides the topic title for that slide only; part badges count only slides that share a title. Phrase titles and takeaways positively: avoid "X, not Y" contrasts unless the negation is the point.
4. Give every `concept` slide exactly one animated scene: `figure[data-scene="CxR"]` (a grid of at most 6 columns by 3 rows). It contains, in order:
   - `ul[data-actors]`: each `li` has a unique `data-id`, a free cell in `data-at="col,row"` and a `data-shape` from `SCENE_SHAPES` in `build_course.py` (for example `device`, `node`, `screen`, `server`, `broker`, `db`, `user`, `cert`). Labels are 1–30 characters; an optional `data-value` is at most 18.
   - Optionally, `ul[data-wires]`: one `li data-from data-to` per connection, with a label of at most 22 characters.
   - `ol[data-steps]`: 2–6 steps of 1–32 words of narration. Each step's `data-act` holds `;`-separated actions: `flow a b [text]`, `set id text`, `link a b`, `unlink a b`, `cut a b`, or `glow`, `ok`, `warn`, `fail`, `dim`, `clear`, `show`, `hide` followed by one or more actor IDs. `flow`, `link`, `unlink` and `cut` need a declared wire, and action text is at most 18 characters.
   - `figcaption`.

   `data-demo` instead turns the figure into one of the interactive simulations (`binding`, `link-mode`, `alias`, `certificate`, `buffer`, `failover`, `entitlement`, `runtime-timer`, `mqtt`), and its steps need no `data-act`. Practice slides may use a plain ordered list directly in the slide; it is shown as a simple numbered list, without animation. Scenes and simulations are rendered in a single animation style (isometric blocks), so check each changed slide once. The step text is what screen readers, print and the reader display, so it must explain the mechanism on its own.
5. Register precise sources in `course\authoring\sources-t1.json`, `sources-t2.json` or `sources-t3.json`. Record the applicable version and use `reviewed-documentation` only for a genuinely read source; inherited pointers remain `curriculum-reference`.
6. Run `build_course.py`, review the generated pages (play each changed scene), and run the checks in the root README. The browser tests require every slide, English and Italian, to fit 1280x720 and 1920x1080 without scrollbars: split a slide instead of shrinking its text. Commit changed authored and generated files together.
7. Apply the same change to the Italian fragment `course\authoring\it\chapters\chNN.html` (see "Italian translation" below); the build fails until both languages match.

### Italian translation

Each English fragment has an Italian twin with the same file name under `course\authoring\it\chapters`. The builder accepts a translation only if it keeps every element, ID, class, scene shape, grid position, wire and scene action of the English source: only the text and the `data-title`, `data-objective` and `data-value` attributes may differ. Any added, removed or reordered element fails the build with its location, so a change to an English slide must be mirrored in Italian before the site can be regenerated. The same content rules apply, including the label and step-length limits; Italian is longer, so rephrase rather than overflow.

Interface text lives in `course\authoring\it\strings.json`:

- `site`: every string the builder writes (header, home page, chapter titles and data contexts, dialogs). A missing entry fails the build.
- `tags`: optional tag translations; a missing tag stays in English.
- `scripts`: every `t('...')` string in `course.js` and `visuals.js`, published as `assets\strings-it.js`. `{0}`, `{1}` are placeholders. A Python test fails when a script string has no translation.

Use the informal "tu", keep product, Studio UI and API names in English (Model, NetLogic, DataStore, Alias, link modes Read/Write), and keep the terminology already used in the other chapters.

The generator uses standard-library Python and shared page functions, not a separate template framework. Do not hand-edit `course\website\chapters`, `course\website\it`, `course\website\modules\m*.html`, the generated catalog and metadata assets (`course\website\index.html`, `course\website\assets\course-data.js`, `course-data-it.js`, `strings-it.js`) or anything in `course\build-reports`. The exception is the hand-written Italian exercises page, `course\website\it\exercises\exercises.html`.

`coverage.json` locates each topic/subpoint's slides; a shared topic-level destination does not independently establish semantic coverage. Review the actual prose. Use original explanations and diagrams, not copied training-PDF imagery. Verify release-dependent features against official help and any Optix API example against the NetLogic CheatSheet and the installed product. Documentation review is not an emulator test.

To synchronize an unchanged topic structure from the external master:

```powershell
python .\tools\workbook\build_course.py --sync-csv "..\FTOptix_Course_Tiers_Chapters_Topics.csv"
```

Topic changes are deliberately rejected. Review/remap the affected content and legacy destinations before explicitly updating the snapshot and `course\authoring\curriculum-lock.json`; never remove the lock simply to make a failing check pass. IDs are language-independent; English is under `course\authoring\en` and Italian under `course\authoring\it`.

Exercises and the component reference remain hand-authored optional resources. Do not add answers or instructor-only assets anywhere under `course\website`: the whole folder is public.

### Improve documentation

Place the document by class (see below), keep links relative, and run a link check before you ask for a review.

### Extend quiz capabilities

Larger changes (generated quizzes, analytics, final exams, persistence) are planned in [docs/TRAINING_PLATFORM_VISION.md](docs/TRAINING_PLATFORM_VISION.md). Please discuss a feature with the maintainers before building it, so it fits the plan. Keep the server free of runtime dependencies unless the maintainers agree otherwise.

## Before Opening a Pull Request

Run these from the repository root and confirm each one.

- [ ] **Relevant tests pass.** Run the course generation/unit/browser checks for course changes; run quiz tests if quiz behavior changed. Do not substitute one suite for the other.
- [ ] **The workbook still opens.** Check deterministic output, links and the Pages boundary, then inspect affected slides, narrow layouts and print. Keep the known missing-answer-key failure visible until the owner resolves it.
- [ ] **Question banks validate.** If you touched `quiz/question-banks/`, run the check in [docs/QUESTION_BANK_FORMAT.md](docs/QUESTION_BANK_FORMAT.md), section 8, and play the changed day once in the quiz.
- [ ] **Trainer-only assets stay protected.** Nothing from `tools/wayground/` (answer key, spreadsheets) is copied into or linked from `course/website/`. `verify_workbook.js` checks this for that folder.
- [ ] **No secrets or private data.** No credentials, `.env` files, keys, participant names or exported results in the change.
- [ ] **No stray files.** Do not commit `node_modules`, logs, test output or editor files; `.gitignore` covers them.
- [ ] **Documentation matches.** If you changed behavior, update the document that describes it.
- [ ] **Line endings.** Leave them to [.gitattributes](.gitattributes); do not convert files by hand.

The Pages workflow runs course checks before uploading only `course/website`. It does not deploy when the existing missing-answer-key gate fails. Pull-request review still requires an editorial/technical read; automated coverage counts do not judge teaching quality.

### For reviewers

Check that the list above was done, that the diff contains only the intended files, that nothing under `course/website/` is trainer-only, and that scoring behavior did not change unless the pull request says so.

## Documentation Guidelines

Every document belongs to one class. The class decides where it lives.

| Class | Goes in | Example |
| --- | --- | --- |
| Project documentation: how to use or run a part | `README.md` at the root or beside the component | [quiz/README.md](quiz/README.md) |
| Architecture and design: how the platform and repository work | `docs/` | [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) |
| Specifications of formats | `docs/` | [docs/QUESTION_BANK_FORMAT.md](docs/QUESTION_BANK_FORMAT.md) |
| Roadmap and vision | `docs/` | [docs/TRAINING_PLATFORM_VISION.md](docs/TRAINING_PLATFORM_VISION.md) |
| One-off investigations, migrations, recovery records | `internal/<topic>/` | [internal/recovery/](internal/recovery/README.md) |

- Start a record with its date and scope. Do not edit a record later except to fix a link.
- Link with relative paths, never drive letters or absolute paths.
- State what exists, not what is hoped for. Put plans in the roadmap.
- Keep `docs/` small: a document about something that already happened belongs in `internal/`.

## Roadmap

Where the platform is going, and the phases for quizzes, analytics, the final exam and certificates, is in [docs/TRAINING_PLATFORM_VISION.md](docs/TRAINING_PLATFORM_VISION.md). Check it before proposing a larger change.

## Working Practice

Work on a branch, open a pull request and ask for a review before merging to `main`. Branch protection and required reviewers are not defined yet; they are decided when the repository is created in the ASEM organization.
