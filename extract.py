"""
extract.py — parse interview files and classify bullets into themes via LLM.

Design: the SCRIPT copies the text verbatim; the LLM only assigns themes.
This guarantees verification will pass for all extracted items.
Speaker is read from the file header, never from the model.

Types:
  direct_quote    — bullet starts with an opening double-quote
  note_with_quote — interview note containing an embedded quoted phrase
  interview_note  — all other bullets
"""
import json
import re
import anthropic
from pathlib import Path
from config import API_KEY, EXTRACT_MODEL, THEMES, MIN_WORDS


def parse_speaker(header_line):
    """Extract speaker from 'GNP FOUNDATION — INTERVIEW NOTES (N of 5) | Speaker Name'."""
    if '|' in header_line:
        return header_line.split('|', 1)[1].strip()
    return header_line.strip()


def detect_embedded_quote(text):
    """
    Find the first quoted phrase inside text (3+ chars).
    Used for note_with_quote classification when text does NOT start with a quote.
    """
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

    # Speaker from first non-empty line (file header)
    speaker = ""
    for line in lines:
        if line.strip():
            speaker = parse_speaker(line.strip())
            break

    # Collect all bullet lines
    raw_items = []
    for lineno, line in enumerate(lines, 1):
        stripped = line.strip()
        if not stripped.startswith('- '):
            continue  # skip header, section headings, blank lines
        bullet_text = stripped[2:]  # remove '- '
        item_type, embedded_quote = classify_type(bullet_text)
        raw_items.append({
            "idx": len(raw_items),
            "text": bullet_text,
            "type": item_type,
            "embedded_quote": embedded_quote or "",
            "line": lineno,
        })

    # Skip 1-2 word labels; keep everything else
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
    response = client.messages.create(
        model=EXTRACT_MODEL,
        max_tokens=4096,
        messages=[{"role": "user", "content": prompt}],
    )

    # content[0] may be a ThinkingBlock (adaptive thinking); find the TextBlock
    raw = next(block.text for block in response.content if block.type == "text").strip()
    raw = re.sub(r'^```(?:json)?\s*\n?', '', raw)
    raw = re.sub(r'\n?```\s*$', '', raw)

    assignments = json.loads(raw)
    theme_map = {a["idx"]: a["theme"] for a in assignments}

    # Build result — text from candidates (original source), NOT from the model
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
