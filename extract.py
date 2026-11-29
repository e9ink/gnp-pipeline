"""
extract.py — parse interview files and classify bullets into themes via LLM.

Design: the SCRIPT copies the text verbatim; the LLM only assigns themes.
This guarantees verification will pass for all extracted items.
Speaker is read from the file header, never from the model.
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


def extract_from_file(filepath):
    """
    Parse bullet lines, classify into themes via LLM.
    Returns (items, skipped_count, speaker).

    items: list of dicts with keys theme, quote, speaker, file, type, line.
    quote is the verbatim bullet text from the source file (minus leading '- ').
    type is 'direct_quote' if the bullet starts with a double-quote mark,
    otherwise 'interview_note'.
    skipped_count: items dropped because they had fewer than MIN_WORDS words.
    """
    text = Path(filepath).read_text(encoding='utf-8')
    lines = text.splitlines()

    # Speaker from first non-empty line (file header)
    speaker = ""
    for line in lines:
        if line.strip():
            speaker = parse_speaker(line.strip())
            break

    # Collect all bullet lines with their line numbers
    raw_items = []
    for lineno, line in enumerate(lines, 1):
        stripped = line.strip()
        if not stripped.startswith('- '):
            continue  # skip header, section headings, blank lines
        bullet_text = stripped[2:]  # remove '- '
        # direct_quote: bullet IS a direct quote (starts with opening double-quote)
        is_dq = bullet_text.startswith('"') or bullet_text.startswith('“')
        raw_items.append({
            "idx": len(raw_items),
            "text": bullet_text,
            "type": "direct_quote" if is_dq else "interview_note",
            "line": lineno,
        })

    # Apply minimum-word filter; count and report skipped items
    skipped = sum(1 for item in raw_items if len(item["text"].split()) < MIN_WORDS)
    candidates = [item for item in raw_items if len(item["text"].split()) >= MIN_WORDS]

    if not candidates:
        return [], skipped, speaker

    # Build prompt: LLM sees the TEXT and assigns themes; it does NOT copy text back
    items_text = "\n".join(f"[{c['idx']}] {c['text']}" for c in candidates)
    theme_list = "\n".join(f"- {t}" for t in THEMES)

    prompt = (
        "Classify each numbered item into the most relevant theme. "
        "Return JSON only — no markdown, no explanation.\n\n"
        f"THEMES:\n{theme_list}\n\n"
        f"ITEMS:\n{items_text}\n\n"
        'Return: [{"idx": N, "theme": "exact theme name from the list above"}]\n'
        'Include every item. Use "Other" if none of the themes fit clearly.'
    )

    client = anthropic.Anthropic(api_key=API_KEY)
    response = client.messages.create(
        model=EXTRACT_MODEL,
        max_tokens=2048,
        messages=[{"role": "user", "content": prompt}],
    )

    # content[0] may be a ThinkingBlock (adaptive thinking); find the TextBlock
    raw = next(block.text for block in response.content if block.type == "text").strip()
    # Strip markdown code fences if the model wrapped the JSON
    raw = re.sub(r'^```(?:json)?\s*\n?', '', raw)
    raw = re.sub(r'\n?```\s*$', '', raw)

    assignments = json.loads(raw)
    theme_map = {a["idx"]: a["theme"] for a in assignments}

    # Build result — text from candidates (original source), NOT from the model
    result = []
    for c in candidates:
        result.append({
            "theme": theme_map.get(c["idx"], "Other"),
            "quote": c["text"],       # verbatim from file
            "speaker": speaker,
            "file": str(filepath),
            "type": c["type"],
            "line": c["line"],
        })

    return result, skipped, speaker
