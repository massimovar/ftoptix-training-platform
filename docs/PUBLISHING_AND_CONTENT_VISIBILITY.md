# Publishing and Content Visibility

## Publication boundary

The Pages workflow uploads **only `course/website`** after the course checks; its contents become the site root. It contains the participant catalog, 42 chapter pages, shared static assets, optional exercises and the component reference.

| Content | Tracked | Included in Pages |
| --- | --- | --- |
| Participant chapters, catalog and public metadata search | Yes | Yes |
| Everything written by hand under `course\authoring` | Yes | Only as generated pages; `site\` is copied as is |
| Quiz, question banks and server | Yes | No |
| Build tools, tests, documentation and Wayground spreadsheets | Yes | No |
| Local `ANSWER_KEY.md`, `internal`, credentials and participant results | No | No |

**Outside Pages does not mean confidential.** The repository's existing ignore policy describes it as public. Tracked question banks and spreadsheets are therefore readable by repository visitors. Their exclusion from Pages only keeps them out of participant delivery. Never store secrets or confidential trainer material in tracked files without an appropriate repository/access policy.

## Print and quiz

Printing a chapter shows all its slides, always in the light colours.

The quiz remains a separate Node application. Its question banks contain answers and are sent to participant browsers because grading is client-side; they are not secret merely because they are not in Pages.

## Routes and local use

| Resource | Path relative to `course/website` (and to the Pages site root) |
| --- | --- |
| Catalog | `index.html` |
| Chapters | `chapters/ch01.html` through `chapters/ch42.html` |
| Exact slide | `chapters/ch35.html#ch35-t04-s04` |
| Exercises | `exercises/exercises.html` |
| Component reference | `component-reference/component-reference.html` |

The course works from local files and beneath a GitHub Pages project subpath.

## Checks and release blockers

Before the upload, the workflow checks that the generated site is up to date and runs the Python tests and the Node search tests. The Chromium browser tests and `verify_workbook.js` are not part of it: run them locally before a commit. The browser tests cover:
- local-file use and project-subpath hosting
- the sticky tier menu, collapsible tiers and metadata search
- the prerequisite dialog and all-slide traversal
- every slide fitting 1280x720 and 1920x1080 without scrollbars
- small-screen navigation, print and no-JavaScript reading

Public output is checked for references to private paths, and fixture tests check the HTML and catalog metadata. These checks supplement editorial review; they do not prove a source claim or an Optix runtime example.

The existing `verify_workbook.js` also requires `tools\wayground\ANSWER_KEY.md`. It is absent and git-ignored, so **this check still fails**. The workflow does not run it, because it would block every publication: a public checkout cannot obtain that private file.

Technical material is original, grounded in official documentation and clearly qualified historical examples. No PDF imagery or bulk extracted slides are redistributed. Source-review status lives in `course\authoring\sources-t*.json`; target-specific Optix execution remains unverified. Public examples and browser simulations are not commissioning instructions for live equipment.

From the repository root:

```powershell
python .\tools\workbook\build_course.py --check
node .\tools\workbook\verify_workbook.js
```

Do not report the final command as passing while the missing-answer-key failure remains. No repository push or publication is implied by building or checking the local course.
