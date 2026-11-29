# CLAUDE.md — Project rules

## Logging rule
After every response, append an entry to SESSION_LOG.md with: time, what was asked, what was done (files created/changed, commands run), decisions made and why, any errors or wrong outputs and how fixed, anything rejected or corrected. Keep each entry to 3–6 lines. Append only; never rewrite earlier entries.

## Code rules
- Keep the code minimal and readable; change only what's needed
- Never normalise dashes or reword quotes in the pipeline
- Verification is pure Python with no AI
- The speaker comes from the file header, never from the LLM
- Run the code and show the output after each change
