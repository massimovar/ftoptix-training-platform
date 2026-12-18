# Question Bank Format

The specification of the quiz question banks as they exist today. It documents only what the current files and the current quiz runtime do; it defines no future format (see section 11).

The banks are the JSON files in [quiz/question-banks/](../quiz/question-banks/). The quiz server serves them at `/data/dayN.json`. For where they sit in the system see [ARCHITECTURE.md](ARCHITECTURE.md).

## 1. Scope

- One bank per training day. A participant takes one day's bank at a time.
- Banks are content: edit the JSON, reload the page, no build step.
- The banks are **not secret**: the browser receives every answer and explanation because grading runs in the browser.
- This format is unrelated to the Wayground spreadsheets in `tools/wayground/`, which are a separate, trainer-only set with a different schema and different questions. Do not convert between them.

## 2. Files and Naming

| Item | Rule |
| --- | --- |
| Location | `quiz/question-banks/` |
| Name | `day<N>.json`, where `<N>` is the training day number |
| Served at | `/data/day<N>.json` (the runtime requests `data/day${day}.json`) |
| Encoding | UTF-8, valid JSON, no comments, no trailing commas. The current files have no byte order mark |
| Days in use | 1, 2, 3 and 4 |

The four current banks:

| Day | `title` | Questions | Scored | Bonus | single-choice | multi-choice | true-false |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | Day 1 — Getting Started & UI Basics | 11 | 10 | 1 | 7 | 1 | 3 |
| 2 | Day 2 - UI Advanced, Data Logging & Types | 21 | 20 | 1 | 17 | 4 | 0 |
| 3 | Day 3 - NetLogic, REST APIs, OPC UA & MQTT | 21 | 20 | 1 | 17 | 4 | 0 |
| 4 | Day 4 — NetLogic, Recipes & Deployment | 21 | 20 | 1 | 13 | 4 | 4 |
| | | **74** | **70** | **4** | **54** | **13** | **7** |

## 3. Document Structure

A bank is one JSON object with three fields:

```json
{
  "title": "Day 1 — Getting Started & UI Basics",
  "description": "Project setup, UI objects, layouts, events, and basic navigation",
  "questions": [ ]
}
```

| Field | Type | Required | Meaning |
| --- | --- | :---: | --- |
| `title` | string | by convention | Human-readable name of the day. **Not read by the runtime** |
| `description` | string | by convention | Short summary of the topics. **Not read by the runtime** |
| `questions` | array of question objects | **yes** | The questions, in the order they are asked. The only field the runtime reads |

The day menu labels shown to participants are written in `quiz/runtime/index.html`, not taken from `title`; the two are independent and currently differ for Days 2 and 3.

## 4. Question Object

Every question is an object with these fields:

| Field | Type | Required | Meaning |
| --- | --- | :---: | --- |
| `type` | string | **yes** | `"single-choice"`, `"multi-choice"` or `"true-false"` |
| `question` | string | **yes** | The question text, shown as plain text (any HTML is shown literally, not rendered) |
| `options` | array of strings | single and multi | The answer choices, shown in the order given. Today 4 or 5 per question. A `true-false` question has none |
| `answer` | integer, array of integers or boolean | **yes** | The correct answer; its form depends on `type` (section 5) |
| `explanation` | string | by convention | Shown in the answer review. An empty string is allowed and shows nothing |
| `bonus` | boolean | no | `true` marks a bonus question that is asked but not scored. Omit it for normal questions |

Observed in the current banks: all 74 questions have `type`, `question`, `answer` and `explanation`; 3 have an empty `explanation`; `bonus` appears only as `true`, on the last question of each bank; any other fields are ignored.

### Question order

Questions are asked in file order and options are shown in file order. Nothing is shuffled. The progress line counts every question, bonus included ("Question 3 / 11").

## 5. Question Types and Answers

Indexes are **zero-based**: `0` is the first option.

| `type` | `options` | `answer` | Participant control |
| --- | --- | --- | --- |
| `single-choice` | required | one integer: index of the correct option | radio buttons |
| `multi-choice` | required | array of distinct integers: indexes of **all** correct options | check boxes; the runtime adds the hint "Select all that apply" |
| `true-false` | not used | `true` or `false` (a JSON boolean) | fixed True / False radio buttons |

The runtime recognizes `multi-choice` and `true-false`; **any other `type` is treated as `single-choice`**. Do not rely on that: use one of the three values.

Examples taken from the current banks:

```json
{
  "type": "single-choice",
  "question": "What file format does FT Optix use to store project files?",
  "options": ["XML files", "YAML files", "JSON files", "Binary proprietary format"],
  "answer": 1,
  "explanation": "FT Optix uses YAML-based files to store the project information model, making them human-readable and version-control friendly."
}
```

```json
{
  "type": "multi-choice",
  "question": "Which of the following are valid UI object types in FT Optix? (Select all that apply)",
  "options": ["Button", "TextBox", "CircularGauge", "DataGridView", "Console"],
  "answer": [0, 1, 2, 3],
  "explanation": "Button, TextBox, CircularGauge, and DataGridView are all standard UI types. Console is not a UI object type in FT Optix."
}
```

```json
{
  "type": "true-false",
  "question": "FT Optix supports both Windows and Linux as runtime targets.",
  "answer": true,
  "explanation": "FT Optix Runtime can run on Windows (x64) and Linux (x64 and ARM), enabling deployment on a variety of hardware."
}
```

A bonus question is an ordinary question with `"bonus": true`. This one is the last question of Day 1:

```json
{
  "type": "single-choice",
  "question": "BONUS: After surviving Day 1 of training, what is the best way to recover in Prague?",
  "options": [
    "Walk across Charles Bridge while mentally reviewing PanelLoaders",
    "Order a Trdelnik and pretend it is a ScrollView wrapping around a cylinder",
    "Visit a beer garden and debate YAML vs XML with colleagues",
    "All of the above (optimal knowledge retention strategy)",
    "Skip recovery, open the IDE and keep practicing"
  ],
  "answer": 3,
  "explanation": "All of the above! Prague offers the perfect balance of culture, food, and engineering debates. Enjoy the city and recharge for Day 2!",
  "bonus": true
}
```

The "BONUS:" prefix in the text is only a convention. **The `bonus` flag alone decides whether a question is scored.**

## 6. Scoring Model

Grading runs in the participant's browser (`quiz/runtime/js/quiz-engine.js`).

| Rule | Behavior |
| --- | --- |
| Points | 1 point for each correctly answered question that is **not** a bonus |
| Bonus questions | Asked, shown in the review, but excluded from both the points and the total |
| Unanswered | Wrong |
| `single-choice` | Correct only if the chosen index equals `answer` |
| `true-false` | Correct only if the chosen value equals `answer` |
| `multi-choice` | Correct only if the chosen set of indexes equals `answer` exactly. Order does not matter. **No partial credit**: a missing or an extra choice makes it wrong |
| Percentage | `round(correct / scored total x 100)` |
| Result message | 80% or more: passed; 60% to 79%: almost there; below 60%: needs practice. Shown only; not stored |
| Retry | Clears the answers in the browser. Earlier attempts stay on the server |

What is sent to the server is only `player`, `day`, `score` (the points) and `total` (the number of scored questions). The server recomputes the percentage, adds a timestamp and keeps the attempt in memory. It never sees individual answers and does not check them against the bank.

Ranking on the leaderboard: percentage, highest first; ties by earlier submission. Every attempt is its own row, including retries; "All Days" lists attempts and is not a per-participant total.

## 7. Adding Questions and Training Days

### Add a question to an existing day

1. Open `quiz/question-banks/day<N>.json`.
2. Add a question object to `questions` at the position where it should appear. Copy an example from section 5 and keep the field names exactly.
3. Make `answer` match `options`. If you insert or reorder options, update every index.
4. Run the check in section 8.
5. Reload the quiz page. The server sends no-cache headers, so no restart or build is needed. The questions are fetched when a participant presses Start, so a participant already in the middle of a quiz keeps the old questions until they reload.
6. Run `npm test` in `quiz/`. The tests pin today's counts (Day 1: 11 questions, 10 scored; Days 2 to 4: 21 and 20) and a Day 1 submission total of 10, so **changing the number of questions or scored questions fails the tests until the expected numbers in `quiz/tests/recovery.test.js` are updated in the same change**.

Keep one bonus question last in a bank if you want to follow the current convention; the runtime does not require it.

### Create a new training day

A new day is currently a **code change, not only a content change**, because the days 1 to 4 are written into the runtime:

| Where | What |
| --- | --- |
| `quiz/question-banks/day<N>.json` | New bank, as above |
| `quiz/runtime/js/quiz-engine.js` | The day check accepts only 1 to 4 and shows "Invalid quiz day" otherwise |
| `quiz/runtime/index.html` | One menu card per day, with its own label |
| `quiz/runtime/leaderboard.html` | One filter tab per day; attempts for other days appear only under "All Days" |
| `quiz/tests/recovery.test.js` | Expects exactly the menu days 1 to 4 and today's counts |

The server needs no change: it does not check the day number against the banks. To replace the content of an existing day, edit its JSON only.

## 8. Validation

There is **no schema validator in the repository**. The only automated checks are the test pins mentioned above and the quiz's own behavior at run time, so check a bank yourself before committing.

What the runtime requires:

- the file is valid JSON and `questions` is a non-empty array;
- every question has a non-empty `question` and one of the three `type` values;
- `single-choice` and `multi-choice` have an `options` array with at least two entries; `true-false` needs none;
- `single-choice` `answer` is an integer within the options; `multi-choice` `answer` is a non-empty array of distinct integers within the options; `true-false` `answer` is a boolean;
- at least one question is not a bonus question.

An ad hoc check of exactly those rules, run from the repository root in PowerShell. It is not a repository tool and does not judge the training content; keep it in step with this section:

```powershell
@'
const fs = require('fs');
const dir = 'quiz/question-banks';
let problems = 0;
const fail = m => { problems++; console.error('FAIL ' + m); };
for (const file of fs.readdirSync(dir).filter(f => /^day\d+\.json$/.test(f))) {
  const bank = JSON.parse(fs.readFileSync(`${dir}/${file}`, 'utf8'));
  if (!Array.isArray(bank.questions) || !bank.questions.length) { fail(`${file}: questions must be a non-empty array`); continue; }
  let scored = 0;
  bank.questions.forEach((q, i) => {
    const at = `${file} question ${i + 1}`;
    if (typeof q.question !== 'string' || !q.question.trim()) fail(`${at}: question text missing`);
    if (!q.bonus) scored++;
    if (q.type === 'true-false') { if (typeof q.answer !== 'boolean') fail(`${at}: answer must be true or false`); return; }
    if (!Array.isArray(q.options) || q.options.length < 2) return fail(`${at}: options missing`);
    const ok = n => Number.isInteger(n) && n >= 0 && n < q.options.length;
    if (q.type === 'single-choice') { if (!ok(q.answer)) fail(`${at}: answer must be a valid option index`); }
    else if (q.type === 'multi-choice') { if (!Array.isArray(q.answer) || !q.answer.length || !q.answer.every(ok) || new Set(q.answer).size !== q.answer.length) fail(`${at}: answer must be a list of distinct option indexes`); }
    else fail(`${at}: type must be single-choice, multi-choice or true-false`);
  });
  if (!scored) fail(`${file}: needs at least one non-bonus question`);
  console.log(`${file}: ${bank.questions.length} questions, ${scored} scored`);
}
process.exit(problems ? 1 : 0);
'@ | node
```

It prints one line per bank and exits non-zero on any `FAIL`. On the current banks it reports 11, 21, 21 and 21 questions with 10, 20, 20 and 20 scored. Also play the bank once in a browser: the check cannot tell whether the marked answer is the right one.

## 9. Common Mistakes

| Mistake | Effect |
| --- | --- |
| One-based answer index (`1` for the first option) | The wrong option is marked correct |
| `answer` as a string (`"1"`, `"true"`) | Never matches: the question cannot be answered correctly |
| `multi-choice` with a single number, or `single-choice` with an array | Never matches |
| Reordering or inserting options without updating `answer` | The wrong option is marked correct |
| A `true-false` question with `options` | Ignored; misleading to the next editor |
| Forgetting `"bonus": true` on a "BONUS:" question | It counts toward the score |
| `bonus` on every question, or on all questions of a bank | Nothing is scored: the result shows `NaN%` and the server rejects the submission (HTTP 400, because the total is 0) |
| A `single-choice` or `multi-choice` question without `options` | The quiz fails when that question is displayed |
| A misspelled `type` (`"single"`, `"multiple-choice"`) | Treated as `single-choice`, so a `multi-choice` answer array never matches |
| Repeating "select all that apply" in a `multi-choice` question | Harmless but redundant: the runtime shows the hint itself (9 of the 13 current ones repeat it) |
| HTML in the text (`<b>…</b>`) | Shown as literal text |
| Trailing comma, comments or smart quotes in the JSON | The bank fails to load: "Failed to load quiz" |
| Changing the number of questions without updating the tests | `npm test` fails |

## 10. Assumptions

- Text is plain text; there are no images, code blocks, categories, difficulty, time limits or question identifiers.
- A bank belongs to one training day; questions are not shared or pooled across days.
- The participant sees questions in file order; the answer review after the result is optional.
- Day numbers are whole numbers from 1 to 4.
- A stored attempt carries only `player`, `day`, `score`, `total`, `percent` and `timestamp`. The bank has no version or question identifiers, so a changed question cannot be told apart in stored scores. Scores are not kept beyond the server's memory anyway.

## 11. Future Evolution

Generated question sets, question categories, bonus handling and other changes to quizzes are planned in [TRAINING_PLATFORM_VISION.md](TRAINING_PLATFORM_VISION.md). This document does not define them. When a change to the format ships, it is specified here and the sections above are updated.
