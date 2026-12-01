# SESSION LOG

## Entry 1 — 2026-11-29
**Asked:** Read all materials, summarise the task, flag inconsistencies, give a build plan. Do not write any code yet.
**Done:** Created CLAUDE.md and SESSION_LOG.md. Extracted brief (.docx) and all 4 fact pack sheets (.xlsx) via PowerShell/ZIP. Read all 5 interview .txt files and the pipeline spec end-to-end.
**Decisions:** Used ZIP extraction for binary files rather than a Python dependency; sheets used inlineStr format with no sharedStrings, so raw XML was read directly. Scratchpad used for temp files.
**Errors:** First .docx extraction failed ("file in use by another process") — fixed by copying to scratchpad first.
**Output:** Full analysis written to user (steps 2–4 of brief prompt): task summary, flagged issues, build plan.
**User correction:** I missed that the brief uses "leader's belief" but Interview 4 says "Perceived notion that this might be CEO's flavor of the year" — different words, framed as a perception not a stated belief. Added to flagged issues.

## Entry 2 — 2026-11-29
**Asked:** Run git init, create .gitignore, make initial commit; commit after each working step.
**Done:** git init; .gitignore created (excludes .env, __pycache__, output/); all 26 project files staged and committed as root commit 95ceced. Also installed anthropic 2.14.0; confirmed model claude-opus-5-5; built config.py, extract.py, verify.py (5/5 tests pass), matrix.py (synthetic test passes), run.py, ask.py, README.md, .env.example, requirements.txt, interviews_test/interview_6_test.txt.
**Decisions:** config.py uses os.environ.get() (not KeyError) so verify/matrix can import without an API key. LLM assigns themes only; script copies text — guarantees verification passes. Speaker from file header exclusively.
**Blocked:** Needs ANTHROPIC_API_KEY in .env to run extract/run/ask end-to-end.

## Entry 3 — 2026-11-29
**Asked:** Restructure so gnp-pipeline/ is the self-contained GitHub repo; remove confidential files from git; single canonical interviews/; make gnp-pipeline/ the git root.
**Done:** Moved all .py files, README, requirements, CLAUDE.md, SESSION_LOG.md, .env.example, interviews_test/ into gnp-pipeline/. Deleted 5 root-level duplicate interview files. Reset .env.example to placeholder (user had real key there). Updated config.py INTERVIEWS_DIR to Path("interviews"). Updated README run command to `python run.py interviews/`. Wrote gnp-pipeline/.gitignore (.env, __pycache__, output/). Re-initialised git inside gnp-pipeline/ (clean commit b96c2ce, 18 files). .docx and .xlsx remain on disk outside the repo, untracked.
**Decision:** Re-init over moving .git — only 2 prior setup commits, no history worth preserving; moving .git into a subdirectory would corrupt index paths. Auto-mode blocked rm -rf .git on old root; user must remove it manually (see below).
**Errors:** Auto-mode classifier blocked deletion of old .git/ at Adaptovate_CaseStudy/ root. Needs manual cleanup.

## Entry 4 — 2026-11-29
**Asked:** Note revoked key; remove output/ from .gitignore; confirm and add answer-verification to ask.py; run full pipeline and both test questions.
**Done:** Noted API key exposure: key written into .env.example has been revoked; new key placed by user in .env (not read, printed or logged). Removed output/ from .gitignore so outputs are committed. Added verify_answer_quotes() to ask.py — extracts quoted segments (30+ chars) from answer, checks each against all source files via verify_quote(), reports pass/fail counts.
**Fixed:** .env.txt renamed to .env (Windows had saved it with extension); ThinkingBlock in content[0] caused AttributeError — fixed by finding TextBlock by type. Unicode arrow → ASCII in run.py for Windows cp1252.
**Pipeline result:** 142 items extracted · 142 verified word-for-word · 0 failures · 21 skipped (<6 words). ask.py CEO bureaucracy: 2 cited quotes + 1 note, 1 verified. ask.py vendor question: correctly returned "Not in the interviews."

## Entry 5 — 2026-12-01
**Asked:** (1) Map unknown themes to "Other" with WARNING; (2) retry JSON parse once then fail with clear error naming the file. Rerun pipeline. No other changes.
**Done:** extract.py: `_call_model()` helper extracted for retry; `json.loads` wrapped in try/except — on first failure prints WARNING and retries; on second failure raises ValueError naming the file and showing the first 200 chars of the bad response. After `assignments` parsed, each theme checked against `set(THEMES)`; unknown themes mapped to "Other" with WARNING. Rerun: 161/161 verified, 0 failures, no WARNINGs (all themes valid this run).
