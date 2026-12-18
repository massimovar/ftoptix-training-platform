# FT Optix Training Platform: Vision and Roadmap

Status: planning document. **No roadmap feature described here is implemented.** The repository layout is described in [docs/ARCHITECTURE.md](ARCHITECTURE.md).

## 1. Vision

**FT Optix Training Platform**: one product that teaches, checks and certifies FactoryTalk Optix knowledge.

- The **workbook is the source of knowledge.**
- The **quiz application consumes workbook knowledge.** The two are not independent products.

The platform started as the FactoryTalk Optix training delivered in Prague in May 2026: an HTML workbook plus a quiz and leaderboard. It should become reusable for future Optix courses and audiences, not only that event:

- instructor-led training
- internal enablement
- customer training
- self-paced learning

## 2. Platform Capabilities

| Capability | Today | Direction |
| --- | --- | --- |
| Workbook | Static HTML slide course generated from the curriculum CSV: 3 tiers, 42 chapters, 238 topics, plus exercises and component reference | Remains the single source of knowledge |
| Quiz | Four hand-authored daily banks, live leaderboard, in-memory scores | Generated from workbook content (section 4) |
| Analytics | None | Per-chapter and per-question insight (section 6) |
| Final Exam | None | Generated exams with pass/fail rules (section 7) |
| Certificates | None | Issued from final-exam results (section 7) |
| AI-assisted question generation | None | Reviewable, workbook-grounded generation (section 4, Phase 3) |

## 3. Repository Strategy

- **Single repository** (monorepo) so content, quiz code, tools and documentation change together.
- **Shared ownership.** Hosted under the **ASEM organization** as a company asset, not a personal account. Repository name and visibility are to be confirmed; nothing has been created or pushed yet.
- Collaborative maintenance: **pull requests, reviews, bug tracking** (issues) and protected `main`.

Layout (see [docs/ARCHITECTURE.md](ARCHITECTURE.md) for details):

```text
ftoptix-training
|-- course/     the training course
|   |-- authoring/      everything written by hand (edit only here)
|   `-- website/        published site, entirely generated (never edit)
|-- quiz/       server, runtime (browser files), question-banks, tests
|-- docs/       contributor documentation and this vision
|-- SKILL/      rules and progress of the course realignment
|-- internal/   maintainer-only history (recovery and migration records)
`-- tools/      generators and launchers
```

Candidate future areas (generator, analytics, exams) are **not created yet**; add them only when the corresponding work starts.

## 4. Quiz Evolution

Today questions are authored by hand: Day 1 to Day 4 each map to one predefined JSON file. Scoring rules stay as they are until a change is deliberately agreed and tested.

### Phase 1: Semi-automatic generation

The trainer selects completed chapters, for example Chapter 1, Chapter 2 and Chapter 5. The system generates:

- questions
- correct answers
- distractors
- score configuration

Output: a generated quiz JSON (for example `day1.json`) in the existing question-bank format.

### Phase 2: Dynamic generation

The trainer selects the chapters **actually completed on that training day**.

- Example: completed Chapter 1 and Chapter 2; skipped Chapter 3.
- **Skipped chapters must not generate questions.** The quiz contains only topics covered in class.

### Phase 3: AI-assisted generation

The system:

- parses workbook chapters
- extracts concepts and learning objectives
- generates questions, distractors and explanations
- generates recap material

**Generated content must always be reviewable before publication.** Nothing generated reaches participants without human approval, and every generated item should record which workbook chapter and version it came from.

## 5. Question Categories and Bonus Questions

Planned categories:

- **Technical**: e.g. "What is the difference between a Variable and a Dynamic Link?"
- **Bonus**
- **Fun**: e.g. the most consumed beer style in the Czech Republic
- **Location**: questions about the city where the training takes place (Prague, Verona, Milan, and so on), e.g. the year the Prague astronomical clock was installed

Current behavior to preserve: each existing bank has one question flagged as bonus, displayed but excluded from the score. Categories are a future extension of that idea.

Bonus questions should improve engagement **without dominating the technical ranking.** Options to evaluate:

- reduced score weight
- tie-breaker only
- separate bonus ranking

## 6. Analytics

Future versions should collect:

- average score per chapter (and per topic)
- most missed questions
- most difficult topics and chapters
- daily ranking
- final ranking
- areas requiring repetition, so the trainer can reinforce them on the next day

Prerequisites include stable question identifiers, a question-bank version and durable score storage (today scores live only in server memory).

## 7. Final Exam and Certificates

Future support for:

- automatic final exam generation
- randomized question pools
- pass/fail rules and thresholds
- certification and certificate generation

A secure exam needs server-side grading and participant identity, which the current prototype does not have.

## 8. Version Control Policy

Version everything required to rebuild and maintain the platform.

**Track:**

- workbook source files, HTML, CSS and JavaScript, images and presentation assets
- quiz runtime, server code, question banks and tests
- scripts, build tools, GitHub workflows and configuration files
- documentation, recovery reports, migration records, architecture documents and roadmaps
- lockfiles and generated data that the product needs at runtime or cannot be rebuilt reliably
- **trainer-only source material** such as `ANSWER_KEY.md`: versioned, but never published

Not being publicly deployed is never a reason to leave a source file out of Git.

**Do not track:**

- `node_modules` and the npm cache
- temporary output, test output and generated logs
- IDE caches and OS-specific files
- credentials, secrets, local environment files and private participant results
- generated artifacts that can be reproduced reliably and are not required for operation

The root `.gitignore` implements this policy, `.gitattributes` fixes line endings, and [docs/PUBLISHING_AND_CONTENT_VISIBILITY.md](PUBLISHING_AND_CONTENT_VISIBILITY.md) separates what is versioned from what is deployed. Working practice: branch, pull request, review, merge to `main`.

## 9. Sequencing

1. Reorganize the repository (done in this change; not yet committed or published).
2. Publish under the ASEM organization and agree branch protection and review rules.
3. Supported-runtime validation and automated checks in CI (Recovery Plan, Priority 2).
4. Question-bank ownership, stable IDs and durable scores (Recovery Plan, Priority 3).
5. Phase 1 generation, then analytics, bonus categories, final exam and certificates, then Phases 2 and 3.

Select one enhancement at a time against a concrete training scenario, and add acceptance checks before implementing it.
