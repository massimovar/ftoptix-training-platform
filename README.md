# FT Optix Training Platform

Training material for FactoryTalk Optix, in English and Italian:

- **Course:** a static slide site with 3 tiers and 42 chapters, for instructor-led training.
- **Quiz:** four daily quizzes with a live leaderboard, run by a small Node.js server.

**[Open the course online](https://massimovar.github.io/ftoptix-training-platform/)**

> **Work in progress.** All chapters have been rewritten. The quiz questions have not been aligned with the new chapters yet.

## Course

To read it offline, open `course/website/index.html` in a browser. It needs no installation, server or internet connection.

- **Home page:** chapters grouped by tier, with a search box (press `/`) and topic filters. The search covers chapter titles, topics and tags, not the text of the slides.
- **Chapters:** each chapter lists its prerequisites when you open it. The numbered side menu leads to every chapter, topic and slide.
- **Keyboard:** `←` and `→` change slide, `F` opens the full screen.
- **Language and theme:** the EN | IT switch opens the same slide in the other language. Light and dark themes are available.
- **Print:** printing a chapter prints all its slides.
- **Extras:** exercises (English and Italian) and a component reference (English only).

The technical reference is the official FactoryTalk Optix documentation. The exercises and examples have not all been tried in FT Optix Studio.

## Quiz

It needs Node.js. From the `quiz` folder:

```powershell
npm start
```

Then open `http://localhost:8000/`. Scores are kept in memory and are lost when the server stops. Use it only on a trusted classroom network: there is no login. Details: [quiz/README.md](quiz/README.md).

On Windows, `tools/start-training.bat` opens the course and starts the quiz.

## Edit the course

| Folder | Content | Edit it? |
| --- | --- | --- |
| `course/authoring/` | Curriculum CSV, sources, chapters (`en/`, `it/`), styles, scripts, exercises | Yes, only here |
| `course/website/` | The finished site | No, the build writes it |
| `quiz/` | Quiz server, pages and question banks | Yes |
| `tools/` | Course builder, tests and Wayground spreadsheets | Yes |
| `docs/` | Project documentation | Yes |

After a change in `course/authoring/`, build the site and run the checks from the repository root. They need Python 3.10+; the last four commands also need Node.js 22+.

```powershell
python tools/workbook/build_course.py
python tools/workbook/build_course.py --check
python -m unittest discover -s tools/workbook/tests -p "test_*.py"
node --test tools/workbook/tests/course.test.js
npm --prefix tools/workbook ci
npm --prefix tools/workbook run test:browser
node tools/workbook/verify_workbook.js
```

If the browser tests do not find Chromium, run `npx playwright install chromium` in `tools/workbook`.

**Known failure:** `verify_workbook.js` does not pass yet, because it expects `tools/wayground/ANSWER_KEY.md`, which is private and not in the repository.

## What is public

GitHub Pages publishes only `course/website/`: every push to `main` runs [.github/workflows/pages.yml](.github/workflows/pages.yml), which checks the course and publishes it. The repository itself is public too, so anyone can read the rest here, including the quiz questions with their answers. Never commit passwords, participant results or private trainer material.

## Documentation

| Document | Content |
| --- | --- |
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | How the project works and where new files belong |
| [docs/QUESTION_BANK_FORMAT.md](docs/QUESTION_BANK_FORMAT.md) | Format of the quiz questions |
| [docs/PUBLISHING_AND_CONTENT_VISIBILITY.md](docs/PUBLISHING_AND_CONTENT_VISIBILITY.md) | What is meant to be published |
| [docs/TRAINING_PLATFORM_VISION.md](docs/TRAINING_PLATFORM_VISION.md) | Planned direction |
| [CONTRIBUTING.md](CONTRIBUTING.md) | Contribution guide, still to be updated to the new course structure |
