"""
verify.py — pure Python, no AI.

Checks every extracted quote against its source file.
Normalises only: (a) whitespace runs → single space, (b) curly/smart quotes → straight.
Never normalises dashes, words, or any other characters.
Reports pass/fail and line number for every item.
"""
import re
from pathlib import Path


def normalise(text):
    """Normalise whitespace and quote marks only. Never normalise dashes."""
    text = re.sub(r'\s+', ' ', text).strip()
    # Curly/smart single quotes → straight
    text = text.replace('‘', "'").replace('’', "'")
    # Curly/smart double quotes → straight
    text = text.replace('“', '"').replace('”', '"')
    return text


def find_line_number(norm_quote, source_text):
    """Return first 1-indexed line number where norm_quote is a substring."""
    for i, line in enumerate(source_text.splitlines(), 1):
        if norm_quote in normalise(line):
            return i
    return None  # found in multi-line span; rare but not a failure


def verify_quote(quote, source_file_path):
    """
    Returns (passed: bool, line_number: int|None, error: str|None).
    A failure means the quote is not a substring of the source after normalisation.
    """
    source = Path(source_file_path).read_text(encoding='utf-8')
    norm_q = normalise(quote)
    norm_s = normalise(source)

    if norm_q in norm_s:
        line_num = find_line_number(norm_q, source)
        return True, line_num, None

    snippet = quote[:70] + ('…' if len(quote) > 70 else '')
    return False, None, f"Not found: '{snippet}'"


def verify_all(items):
    """
    Verify every item in the list.
    Returns (verified_items, failures).
    Only verified items should go to the matrix.
    Failures are reported but never silently fixed.
    """
    verified = []
    failures = []
    for item in items:
        passed, line_num, error = verify_quote(item["quote"], item["file"])
        if passed:
            verified.append({**item, "line": line_num})
        else:
            failures.append({**item, "error": error})
    return verified, failures
