---
name: optix-course-realignment
description: Rules, approval gates, slide conventions and build steps for rebuilding the FactoryTalk Optix training course in this repository, chapter by chapter, in English and Italian. Use this skill for any work on the course, including realigning, writing, translating, reviewing or fixing a chapter, topic or slide; editing anything under course/ (curriculum.csv, sources-t*.json, course.css); changing slide layout or site style; running or debugging build_course.py or its tests; or questions about what is done and what comes next. Use it even for short requests such as "go with chapter 6", "vai col capitolo 6", "fix this slide" or "why does the build fail". Not for the quiz (quiz/) or the Wayground tools (tools/wayground/).
---

# FactoryTalk Optix course realignment

The new course takes its structure from `course/authoring/curriculum.csv` (tiers T1/T2/T3, 42 chapters, English and Italian) and its content from the old course. Massimo owns the content and every decision. Your part is to propose, carry the text over faithfully, and keep the build working.

Paths are relative to the repository root, the folder that holds `course/` and `tools/`. `status.md` is next to this file.

## Before any work

1. Read [status.md](status.md): which chapters are done, what each contains, and the open points. Read it again before each chapter, because it changes after every one.
2. Compare the file sizes listed there with the files on disk. A different size means OneDrive has not finished syncing. Tell Massimo before editing, or you may overwrite newer work.
3. Answer in the language Massimo uses.

When instructions disagree, what Massimo says in the conversation wins over this skill.

Ignore `CONTRIBUTING.md` for now: it describes the previous design with animated slides, and Massimo will revise it later. Do not follow it, edit it or report its conflicts with these rules.

## What needs Massimo's approval

No decision is taken without him. Group open points into one question with options to choose from.

| Action | Condition |
|---|---|
| Start a chapter | His explicit "go" |
| Save course files | After he approves the proposal |
| Fix a typo in source text | His OK |
| Keep a current AI-written topic | Show him its full text first |
| Carry over source content that is wrong, outdated or unconfirmed | Warn him with the evidence; go on only after he confirms |
| Use a topic that no source covers | Write it together with him; he confirms the text |
| Merge slides, or split beyond the module's subheadings | Ask, also when text does not fit at 1280x720 |
| Change Tags, Prerequisites or Topics in the CSV | Ask first |
| Change this file (`SKILL.md`) | Propose the change and wait for his OK |

Never do these:

- Commit, push or touch `.git`. Those are Massimo's.
- Change ID, Tier, Data context or Chapter in the CSV.
- Modify the old course, or propose changes to it.

## Sources

Text dictated by Massimo overrides every source. Otherwise, in priority order:

| Priority | Source | Use |
|---|---|---|
| 1 | Old course: https://andrea-ognissanti.github.io/ftoptix-training/ (repo: https://github.com/andrea-ognissanti/ftoptix-training) | Base content |
| 2 | Original PDF course: https://massimovar.github.io/LearningFTOptix/pdf/ftoptix/FactoryTalk%20Optix%20Technical%20Training.PDF | Where something is missing from the old course, or better written than in it |
| 3 | Current AI content of the new course | Only new topics covered by neither of the above |

- Accuracy check and missing information: [NetLogic CheatSheet](https://github.com/FactoryTalk-Optix/NetLogic_CheatSheet), [FactoryTalk Optix online help](https://www.rockwellautomation.com/en-us/docs/factorytalk-optix/current/contents-ditamap.html), PDF. The old course can be incomplete or outdated. In the help, always look for the latest Optix version (December 2026: 1.8): pages of older versions can contradict it. Say what could not be checked.
- Optix releases, to tag chapters and topics correctly: [latest releases](https://massimovar.github.io/LearningFTOptix/chapters/FTOptix_overview.html#latest-releases).

## Procedure for a chapter

1. Massimo names the chapter and gives the "go".
2. Read the matching old-course module, the PDF pages on the same subject, and the current chapter in EN and IT.
3. Check that content against the CheatSheet, the online help and the PDF. Look for the same subject in earlier and later chapters.
4. Propose the topic → slide map with the source of each topic, the wrong or outdated content found, the overlaps, the CSV Topics text and any Tags change. Ask all open points in one question.
5. After approval, write EN word for word, then IT with the same structure.
6. Check the text word for word against the source, then the build rules, the absence of animations, and the layout.
7. Save the chapter files and the CSV cell together.
8. Build and test. Fix failures.
9. Check that the CSV still matches the chapter. Ask before changing it.
10. Update `status.md`, report the side effects, then propose any change this skill needs (see below).
11. Close with a before/after summary: what was added, replaced, moved or dropped, and why.

## Keeping the skill and status current

- **`status.md`:** update it on your own, without asking, as soon as the facts change: a chapter moves forward, a build or test gives a new result, an open point appears or is settled, or a listed file size changes. Record only what you have verified, and mention the update in your reply.
- **`SKILL.md`:** Massimo and you can both suggest changes. When a rule is missing, wrong or outdated, or he gives an instruction that should last, show him the exact wording you propose. Edit only after his OK.

## Content rules

**Text.** Source text (old course, PDF or dictated) goes into EN word for word. Do not rephrase, shorten or improve it.

**Italian.** Translate with identical structure and the informal "tu". Product, UI and API names stay in English.

**Versions.** Slides, CSV topics and tags do not say from which Optix version a feature exists: it stops being useful over time.

**Mapping old modules to the new structure:**

- Each h2 section of an old module becomes one topic, split into slides along the module's subheadings.
- `data-title` is the old h2. The slide `h2` is the old h3/h4; the build hides it when it equals the title.
- `data-objective` is the topic title.
- An old h3 that stays inside a single slide becomes an `<h3>` in the slide body (small muted label).
- The old module's h1 and intro line go into no slide.
- Parallel headings in Massimo's outline share one heading level; sub-items go one level lower.
- Use one source id per old module (`t1-legacy-m00`, `t1-legacy-m01`), registered in `sources-t*.json`.

**Labs.** The topic title is always "🛠 Hands-on Lab" (IT "🛠 Laboratorio pratico"). In the CSV the text has no emoji: "Hands-on Lab: …".

## Writing slides

The tree is tier → chapter (one CSV row, one file per language) → topic (`section`) → slide (`article`). Each slide holds exactly one `h2`, then one `p.claim`, then one `div.slide-body` with everything else:

```html
<section data-topic="ch06-t01" data-title="Topic title" data-kind="practice" data-objective="Topic title" data-sources="t1-legacy-m02">
  <article class="slide" id="ch06-t01-s01">
    <h2>Subheading</h2>
    <p class="claim">Intro sentence from the source.</p>
    <div class="slide-body">
      <div class="cols">
        <div class="col">
          <h4>First</h4>
          <ul><li>…</li></ul>
        </div>
        <div class="col">
          <h4>Second</h4>
          <ul><li>…</li></ul>
        </div>
      </div>
    </div>
  </article>
</section>
```

As a rule, every title is a new slide. Code goes into the slides, on its own slide when that is clearer.

If the source has no intro sentence, keep an empty `<p class="claim"></p>`, because the build requires the element. `course/authoring/en/chapters/ch04.html` is a real example with columns, nested blocks and a table.

| Class | Use |
|---|---|
| `slide-body` | Content container; add `roomy` for slides with little text. In a `roomy` slide without notes, a single list of up to four items gets the largest text |
| `cols` | Open columns with a thin divider; `cols wide-first` for 3:2. Three `col` with only an `h4` and one `p` each are shown as rows, unless the slide has a second `cols` block |
| `col` | One column or a single block (list, table); its `h4` gets an accent underline |
| `stack` | Stacked blocks inside a column, no divider |
| `note` | Slim note, `note ok` green, `note warn` amber; only when the paragraph starts with a bold label |
| `badge` | Small outlined pill; `badge ok` green |
| `table.compact` | Denser rows |

`card-grid`, `card` and `callout` do not exist.

**Layout:**

- No animations of any kind, site-wide, and zero `figure` elements. Every topic uses `data-kind="practice"`.
- Keep it light: no big coloured boxes, no filled backgrounds, tables without a frame, simple lists, no uppercase transforms. Numbered lists show the number in a thin circle: the style does it, the HTML stays a plain `ol`.
- The intro sentence sits right under the title, and the content starts right below it, never centred. A `note` that closes the slide sits on the bottom edge.
- When a slide has a subtitle, the style shows the subtitle as the large heading and the topic title as a small line above it.
- Side-by-side columns start at the same height. Six parallel items become two `cols` blocks of three.
- Hidden solutions use `details`/`summary`.
- Links use `<a href="…" target="_blank" rel="noopener">`.
- The usable area at 1280x720 is about 890x490 px with 17 px text.
- Full screen (the button below the slide, or F) shows the same slide larger, with the bar still below it. It needs no separate layout.

**Changing the style.** Fix a general request at the root, in the site style and script, not in one chapter. Try a new layout on one slide before extending it. The slide styles are in `course/authoring/site/assets/course.css`: the base is in the block starting "Slide body for content carried over", and the final look is in the last block, starting "Slide style, final layer". Keep that block last. Its sizes are in `em` and follow the slide size, so do not use `vh` or `vw` in it.

## Files

- **`course/authoring/` is written by hand.** Everything you edit is here: `curriculum.csv`, `sources-t*.json`, `en/chapters/`, `it/chapters/`, `it/strings.json`, and `site/` (styles, scripts, exercises, component reference).
- **`course/website/` is written by the build.** Never edit it: change the source in `course/authoring/` and run the build.

**CSV.** CRLF, no BOM, topics separated by ` | `. Change only the target cell. A spreadsheet or CSV library that rewrites the whole file can alter the quoting or line endings of every row. Chapter files use LF.

## Side effects of every change

After every change to content or code, end the reply with its side effects on the project's other files and scripts. Search the repository for what changed (topic or slide id, tag, class, string, function, path); the table below is a starting point, not the full list. Mark each affected file as:

- **Aligned:** updated in the same step, or regenerated by the build.
- **To align:** say what has to change and why, then wait for Massimo's OK.

If nothing else is affected, say so in one line. Leave out `CONTRIBUTING.md` and the expected failures listed under "Build and test".

| Change | Check |
|---|---|
| EN chapter | IT twin, generated pages. If a fact changed: `quiz/question-banks/` and the exercises pages (EN and IT), which are written by hand |
| Topic added, removed, moved or reworded in the CSV | `data-topic` and slide ids (EN and IT), ids used in `tools/workbook/tests/` |
| Tags or Prerequisites | `FILTER_TAGS` in `build_course.py`, `tags` in `it/strings.json`, search and prerequisite tests |
| `sources-t*.json` | `data-sources` in EN and IT; ids are unique across the three files |
| `course.css` | Every slide in both languages |
| Interface text in `course.js` | `scripts` in `it/strings.json` |
| Interface text in `build_course.py` | `site` in `it/strings.json` |
| Functions in `build_course.py` or `curriculum.py` | The Python tests |
| File added, moved, renamed or removed | `CLAUDE.md`, this file, `docs/ARCHITECTURE.md`, scripts that use its path |
| File whose size is listed in `status.md` | `status.md` |

## Build and test

Run from the repository root. These forms work in PowerShell and in Linux shells:

```shell
python ./tools/workbook/build_course.py --check   # validate only, writes nothing
python ./tools/workbook/build_course.py
python -m unittest discover -s ./tools/workbook/tests -p "test_*.py"
npm --prefix ./tools/workbook run test:browser
```

`--check` also reports generated files that are out of date, which is normal before a build. It also reports files in `course/website/` that the build did not write. The browser tests need Node.js and, the first time, `npm --prefix ./tools/workbook ci`. If a check cannot run on this machine, say so; do not report the chapter as tested.

### What the build rejects

- Topics that differ from the CSV in number or order. There is one `section[data-topic="chNN-tNN"]` per CSV topic, with non-empty `data-title`, `data-kind`, `data-objective` and `data-sources` (registered ids only). `data-title` does not have to match the CSV text.
- A slide whose id is not the next `chNN-tNN-sNN`, that lacks a direct-child `h2` or a `p.claim`, or that has fewer than 20 words.
- `script`, `iframe`, `object`, `embed`, `style`, `html` and `body` tags; `style` and `on*` attributes.
- An IT file that does not match EN element for element. Only text, `data-title`, `data-objective` and `data-value` may differ.
- A chapter with no topic, or without any tag used as a site filter (`FILTER_TAGS` in `build_course.py`). Each filter tag must also remain on at least one chapter, so check this before removing a tag.
- A source whose url is not https, or whose status is not `reviewed-documentation` or `curriculum-reference`.

The 21 browser tests also require every slide, EN and IT, to fit 1280x720 and 1920x1080 without scrollbars. Each run stops at the first slide that does not fit, so run them again after a fix.

### Failures that are not content errors

- **Topic count.** When a chapter changes the number of topics, update the total in `test_curriculum.py` (line 38), `docs/ARCHITECTURE.md` (lines 11 and 21) and `docs/TRAINING_PLATFORM_VISION.md` (line 23) in the same step.
- **Tests that check slide text.** One browser test expects the subtitle "Token Cost per Feature" on `ch01-t04-s02`. If a change breaks it, tell Massimo which test fails and why, and ask before changing it.
