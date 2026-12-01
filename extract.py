"""
extract.py — parse interview files and classify bullets into themes via LLM.

Design: the SCRIPT copies the text verbatim; the LLM only assigns themes.
This guarantees verification will pass for all extracted items.
Speaker is read from the file header, never from the model.

Types:
  direct_quote    — bullet starts with an opening double-quote
  note_with_quote — interview note containing an embedded quoted phrase
  interview_note  — all other bullets

Fallbacks (both print a WARNING):
  - No '|' in header -> speaker = formatted filename
  - No '- ' bullets found -> fall back to every non-empty, non-heading line
    (strips leading bullet chars: • · ▪ ▸ *)
"""
import json
import re
import anthropic
from pathlib import Path
from config import API_KEY, EXTRACT_MODEL, THEMES, MIN_WORDS


def parse_speaker(header_line, filepath=""):
    """Extract speaker from '... | Speaker Name'. Falls back to filename with WARNING."""
    if '|' in header_line:
        return header_line.split('|', 1)[1].strip()
    fname = Path(filepath).name if filepath else "unknown"
    stem = Path(filepath).stem.replace('_', ' ').title() if filepath else "Unknown"
    print(f"WARNING: no '|' speaker delimiter in header of '{fname}' — using filename: '{stem}'",
          flush=True)
    return stem


def is_heading(line):
    """Return True if line looks like an ALL-CAPS section heading."""
    stripped = line.strip()
    if not stripped:
        return True
    letters = [c for c in stripped if c.isalpha()]
    return len(letters) > 2 and all(c.isupper() for c in letters)


def detect_embedded_quote(text):
    """Find the first quoted phrase inside text (3+ chars)."""
    m = re.search(r'["“]([^"”]{3,})["”]', text)
    return m.group(1) if m else None


def classify_type(bullet_text):
    """Return (type_str, embedded_quote_or_None)."""
    if bullet_text.startswith('"') or bullet_text.startswith('“'):
        return "direct_quote", None
    embedded = detect_embedded_quote(bullet_text)
    if embedded:
        return "note_with_quote", embedded
    return "interview_note", None


def extract_from_file(filepath):
    """
    Parse bullet lines, classify into themes via LLM.
    Returns (items, skipped_items, speaker).

    items       : list of dicts — theme, quote, speaker, file, type, embedded_quote, line.
    skipped_items: list of dicts — text, line — bullets with fewer than MIN_WORDS words.
    speaker     : str, from file header.

    quote is verbatim from the source file. The LLM never touches it.
    """
    text = Path(filepath).read_text(encoding='utf-8')
    lines = text.splitlines()

    # Speaker from first non-empty line
    speaker = ""
    speaker_lineno = 0
    for lineno, line in enumerate(lines, 1):
        if line.strip():
            speaker = parse_speaker(line.strip(), filepath)
            speaker_lineno = lineno
            break

    # Collect '- ' bullet lines
    raw_items = []
    for lineno, line in enumerate(lines, 1):
        stripped = line.strip()
        if not stripped.startswith('- '):
            continue
        bullet_text = stripped[2:]
        item_type, embedded_quote = classify_type(bullet_text)
        raw_items.append({
            "idx": len(raw_items),
            "text": bullet_text,
            "type": item_type,
            "embedded_quote": embedded_quote or "",
            "line": lineno,
        })

    # Fallback: if no '- ' bullets, use every non-empty non-heading line
    if not raw_items:
        print(f"WARNING: no '- ' bullets found in '{Path(filepath).name}' "
              f"— falling back to all non-heading lines", flush=True)
        for lineno, line in enumerate(lines, 1):
            if lineno == speaker_lineno:
                continue  # skip the header line itself
            stripped = line.strip()
            if not stripped or is_heading(stripped):
                continue
            # Strip leading bullet characters (•, ·, ▪, ▸, *)
            text_clean = re.sub(r'^[•·▪▸*]\s*', '', stripped).strip()
            if not text_clean:
                continue
            item_type, embedded_quote = classify_type(text_clean)
            raw_items.append({
                "idx": len(raw_items),
                "text": text_clean,
                "type": item_type,
                "embedded_quote": embedded_quote or "",
                "line": lineno,
            })

    # Skip single-word labels; keep everything else
    skipped_items = [
        {"text": item["text"], "line": item["line"]}
        for item in raw_items
        if len(item["text"].split()) < MIN_WORDS
    ]
    candidates = [item for item in raw_items if len(item["text"].split()) >= MIN_WORDS]

    if not candidates:
        return [], skipped_items, speaker

    # Build prompt: LLM receives the TEXT and assigns themes; it does NOT copy text back
    items_text = "\n".join(f"[{c['idx']}] {c['text']}" for c in candidates)
    theme_list = "\n".join(f"- {t}" for t in THEMES)

    prompt = (
        "Classify each numbered item into the most relevant theme. "
        "Return JSON only — no markdown, no explanation.\n\n"
        f"THEMES:\n{theme_list}\n\nITEMS:\n{items_text}\n\n"
        'Return: [{"idx": N, "theme": "exact theme name from the list above"}]\n'
        'Include every item. Use "Other" if none of the themes fit clearly.'
    )

    client = anthropic.Anthropic(api_key=API_KEY)

    def _call_model():
        resp = client.messages.create(
            model=EXTRACT_MODEL,
            max_tokens=4096,
            messages=[{"role": "user", "content": prompt}],
        )
        text = next(block.text for block in resp.content if block.type == "text").strip()
        text = re.sub(r'^```(?:json)?\s*\n?', '', text)
        text = re.sub(r'\n?```\s*$', '', text)
        return text

    raw = _call_model()
    try:
        assignments = json.loads(raw)
    except json.JSONDecodeError as first_err:
        fname = Path(filepath).name
        print(f"WARNING: JSON parse failed for '{fname}' — retrying once", flush=True)
        raw = _call_model()
        try:
            assignments = json.loads(raw)
        except json.JSONDecodeError as second_err:
            raise ValueError(
                f"JSON parse failed twice for '{fname}': {second_err}\nResponse was: {raw[:200]}"
            ) from second_err

    valid_themes = set(THEMES)
    theme_map = {}
    for a in assignments:
        t = a["theme"]
        if t not in valid_themes:
            fname = Path(filepath).name
            print(f"WARNING: unknown theme '{t}' returned for '{fname}' — mapping to 'Other'",
                  flush=True)
            t = "Other"
        theme_map[a["idx"]] = t

    result = []
    for c in candidates:
        result.append({
            "theme": theme_map.get(c["idx"], "Other"),
            "quote": c["text"],         # verbatim from file
            "speaker": speaker,
            "file": str(filepath),
            "type": c["type"],
            "embedded_quote": c["embedded_quote"],
            "line": c["line"],
        })

    return result, skipped_items, speaker
