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

## Entry 4b — 2026-11-29
**Asked:** Add themes "What already works" and "Change vendor"; add note_with_quote type (records embedded quoted phrase); dual Q&A verification (per-candidate + quoted-string extraction); matrix sorted by item count with direct-quote counts per theme; MIN_WORDS lowered to 3 (skip 1–2 word labels); list skipped items by text in report; run.py prints theme counts after each run.
**Done:** config.py: 2 new themes, MIN_WORDS=3. extract.py: classify_type() detects note_with_quote via detect_embedded_quote(); skipped returned as list of {text,line} dicts. matrix.py: sorted by count desc; meta line shows direct-quote and note_with_quote counts; embedded_quote shown in markdown and CSV. ask.py: replaced single quoted-string check with dual verification — verify_cited_items() checks candidates whose text appears in answer (against item["file"]); verify_quoted_strings() extracts "..." segments from answer and verifies each against attributed or all source files. Paraphrase-tempting test caught modified excerpt "focusing on one's own domain." (truncated + added period) as FAIL while full verbatim quote passed.
**Pipeline result:** 154 extracted · 154 verified · 0 failures · 9 skipped. Theme counts: Silos 28, Decision-making 26, Skills 17, Comms 16, Other 15, Grantees 14, Readiness 14, Strengths 11, What already works 8, Change vendor 5. interviews_test/ ran clean (8 items, 8 verified).

## Entry 4c — 2026-11-29
**Asked:** MIN_WORDS=2 (single-word skip only); improve retrieval so "What did the Head of Learning say about the vendor?" finds the right items; extract.py fallback for files with no "- " bullets (all non-heading lines) and no "|" header (filename); second test file with "•" bullets and no header; ask.py quoted-string check requires 3+ words; WARNING line above verification when any check fails; README note on theme-count variability.
**Done:** config.py: MIN_WORDS=2 — restored 7 previously-skipped items including "Overly hierarchical", "Smart people", "Mission driven", vendor-adjacent lines. ask.py keyword_match: searchable text now includes item["theme"] and item["speaker"], so "vendor" in question matches "Change vendor" theme and "Head of Learning" matches speaker — retrieval now returns the blocked-vendor item at high rank. extract.py: parse_speaker() warns and falls back to formatted filename when no "|"; after bullet collection, if raw_items empty, prints WARNING and falls back to all non-heading non-header lines stripping leading "•" etc. ask.py: quoted-string filter changed to 3+ words; WARNING printed before verification blocks when total_failures > 0. Created interviews_test/interview_7_no_bullets.txt (• bullets, no | header). Both WARNINGs triggered correctly; 7 items extracted and verified. Confirmed "What did the incumbent change vendor conclude about structure?" still returns "Not in the interviews."
**Pipeline result:** 161 extracted · 161 verified · 0 failures · 2 skipped ("Facilities", "Writing"). Theme counts: Silos 27, Decision-making 26, Skills 19, Comms 17, Grantees 16, Other 15, Readiness 14, Strengths 12, What already works 8, Change vendor 7.

## Entry 5 — 2026-12-01
**Asked:** (1) Map unknown themes to "Other" with WARNING; (2) retry JSON parse once then fail with clear error naming the file. Rerun pipeline. No other changes.
**Done:** extract.py: `_call_model()` helper extracted for retry; `json.loads` wrapped in try/except — on first failure prints WARNING and retries; on second failure raises ValueError naming the file and showing the first 200 chars of the bad response. After `assignments` parsed, each theme checked against `set(THEMES)`; unknown themes mapped to "Other" with WARNING. Rerun: 161/161 verified, 0 failures, no WARNINGs (all themes valid this run).
