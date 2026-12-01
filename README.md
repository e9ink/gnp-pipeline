# GNP Evidence Pipeline

## Run

```
# 1. Add your API key
cp .env.example .env
# edit .env and set ANTHROPIC_API_KEY=sk-ant-...

# 2. Install dependencies
pip install -r requirements.txt

# 3. Run the full pipeline (from inside gnp-pipeline/)
python run.py interviews/

# 4. Ask a question
python ask.py "What did the CEO say about the bureaucracy?"
python ask.py "What did the incumbent change vendor conclude about structure?"
```

## Outputs

| File | Description |
|------|-------------|
| `output/evidence_matrix.md` | Themes → quotes, speaker, file, line, type |
| `output/evidence_matrix.csv` | Same as flat CSV |
| `output/verification_report.md` | Quote counts, pass/fail, any failures listed |

## Normalisation rule (verify.py)

Two normalizations only:
1. Whitespace runs → single space
2. Curly/smart quotes → straight quotes

**Em dashes, words, and all other characters are never normalised.**
If a quote fails verification, it is reported and dropped from the matrix — never silently fixed.

## Assumptions

- Speaker comes from the file header line (`... | Speaker Name`), never from the model.
- Items with fewer than 2 words are skipped (single-word labels); counts and text are listed in the report.
- UPPERCASE section headings are never extracted (the script only processes `- ` bullet lines).
- `direct_quote`: bullet starts with a double-quote character in the source.
- `note_with_quote`: interview note containing an embedded quoted phrase (phrase recorded in `embedded_quote` field).
- `interview_note`: all other bullets.
- `python run.py <folder>` works on any folder of `.txt` files in the same format.
- **Theme counts can vary slightly between runs** because classification is model-driven. The quotes themselves are verbatim from the source files and are verified deterministically — only the theme assignment is non-deterministic.

## Fallbacks (both print WARNING)

- **No `|` in file header** → speaker defaults to formatted filename.
- **No `- ` bullets in file** → pipeline falls back to every non-empty, non-heading line; leading `•` and similar characters are stripped.
