"""
ask.py — answer a question using only verified quotes.

Usage:
    python ask.py "What did the CEO say about the bureaucracy?"
    python ask.py "What did the incumbent change vendor conclude about structure?"

Returns cited quotes when the interviews contain the answer.
Returns exactly: Not in the interviews. — when they don't.
After answering, re-verifies every quoted segment in the answer against the
source files and reports any that fail.
"""
import re
import csv
import sys
import anthropic
from pathlib import Path
from config import API_KEY, QA_MODEL, OUTPUT_DIR
from verify import verify_quote


def load_verified_quotes():
    csv_path = OUTPUT_DIR / "evidence_matrix.csv"
    if not csv_path.exists():
        raise FileNotFoundError(
            f"'{csv_path}' not found — run 'python run.py' first"
        )
    items = []
    with open(csv_path, encoding="utf-8") as f:
        for row in csv.DictReader(f):
            items.append(row)
    return items


def keyword_match(question, items, top_n=15):
    """Return up to top_n items ranked by word-overlap with the question."""
    q_words = set(re.findall(r"\w+", question.lower()))
    scored = []
    for item in items:
        i_words = set(re.findall(r"\w+", item["quote"].lower()))
        score = len(q_words & i_words)
        if score > 0:
            scored.append((score, item))
    scored.sort(key=lambda x: -x[0])
    return [item for _, item in scored[:top_n]]


def verify_answer_quotes(answer, source_files):
    """
    Extract every quoted segment (8+ words) from the answer text and verify
    each one against all source files. Returns a list of result dicts.
    """
    # Match text inside double-quote pairs (straight or curly)
    segments = re.findall(r'["“]([^"”]{30,})["”]', answer)
    if not segments:
        return []

    results = []
    for seg in segments:
        passed_file = None
        passed_line = None
        for filepath in source_files:
            ok, line_num, _ = verify_quote(seg, filepath)
            if ok:
                passed_file = filepath
                passed_line = line_num
                break
        results.append({
            "segment": seg,
            "passed": passed_file is not None,
            "file": passed_file,
            "line": passed_line,
        })
    return results


def ask(question):
    items = load_verified_quotes()
    candidates = keyword_match(question, items)

    if not candidates:
        print("Not in the interviews.")
        return "Not in the interviews."

    # Collect all unique source files for answer re-verification
    source_files = sorted({item["file"] for item in items})

    evidence = ""
    for i, item in enumerate(candidates, 1):
        fname = Path(item["file"]).name
        evidence += (
            f"[{i}] Speaker: {item['speaker']} | File: {fname} | Line: {item['line']}\n"
            f"{item['quote']}\n\n"
        )

    prompt = (
        "Answer the question using ONLY the evidence below.\n"
        "For each point, cite the exact quote and the speaker.\n"
        "If the answer is not in the evidence, reply with exactly: "
        "Not in the interviews.\n"
        "Do not use outside knowledge. Do not paraphrase or alter quotes.\n\n"
        f"QUESTION: {question}\n\n"
        f"EVIDENCE:\n{evidence}"
    )

    client = anthropic.Anthropic(api_key=API_KEY)
    response = client.messages.create(
        model=QA_MODEL,
        max_tokens=1024,
        messages=[{"role": "user", "content": prompt}],
    )

    # content[0] may be a ThinkingBlock; find the TextBlock
    answer = next(block.text for block in response.content if block.type == "text").strip()
    print(answer)

    # Re-verify every quoted segment in the answer against source files
    checks = verify_answer_quotes(answer, source_files)
    if checks:
        passed = [c for c in checks if c["passed"]]
        failed = [c for c in checks if not c["passed"]]
        print(f"\n--- Answer verification: {len(checks)} segment(s) found · "
              f"{len(passed)} verified · {len(failed)} not in source ---")
        for f in failed:
            print(f"  FAIL: '{f['segment'][:70]}…'")
    else:
        print("\n--- Answer verification: no quoted segments to check ---")

    return answer


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print('Usage: python ask.py "your question"')
        sys.exit(1)
    ask(" ".join(sys.argv[1:]))
