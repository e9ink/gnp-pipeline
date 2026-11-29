"""
ask.py — answer a question using only verified quotes.

Usage:
    python ask.py "What did the CEO say about the bureaucracy?"
    python ask.py "What did the incumbent change vendor conclude about structure?"

Returns cited quotes when the interviews contain the answer.
Returns exactly: Not in the interviews. — when they don't.
After answering, checks every candidate whose text appeared in the answer
against the specific source file it was attributed to.
"""
import re
import csv
import sys
import anthropic
from pathlib import Path
from config import API_KEY, QA_MODEL, OUTPUT_DIR
from verify import verify_quote, normalise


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


def verify_cited_items(answer, candidates):
    """
    For each candidate passed to the LLM, check whether its text (normalised)
    appears in the answer. If it does, verify it against the specific source
    file recorded for that item — not against all files.
    Returns one result dict per candidate cited in the answer.
    """
    norm_answer = normalise(answer)
    checks = []
    for item in candidates:
        norm_q = normalise(item["quote"])
        if norm_q not in norm_answer:
            continue  # this candidate was not cited
        ok, line_num, error = verify_quote(item["quote"], item["file"])
        checks.append({
            "quote": item["quote"],
            "speaker": item["speaker"],
            "file": item["file"],
            "passed": ok,
            "error": error,
        })
    return checks


def ask(question):
    items = load_verified_quotes()
    candidates = keyword_match(question, items)

    if not candidates:
        print("Not in the interviews.")
        return "Not in the interviews."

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

    # Re-verify every candidate that appeared in the answer, against its own file
    checks = verify_cited_items(answer, candidates)
    if checks:
        passed_n = sum(1 for c in checks if c["passed"])
        failed_n = len(checks) - passed_n
        print(f"\n--- Answer verification: {len(checks)} item(s) cited · "
              f"{passed_n} verified · {failed_n} failed ---")
        for c in checks:
            fname = Path(c["file"]).name
            status = "PASS" if c["passed"] else "FAIL"
            snippet = c["quote"][:60] + ("..." if len(c["quote"]) > 60 else "")
            print(f"  {status}  [{c['speaker']}]  {fname}")
            print(f"        '{snippet}'")
            if not c["passed"]:
                print(f"        ERROR: {c['error']}")
    else:
        print("\n--- Answer verification: no candidates cited in answer ---")

    return answer


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print('Usage: python ask.py "your question"')
        sys.exit(1)
    ask(" ".join(sys.argv[1:]))
