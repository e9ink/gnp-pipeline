"""
ask.py — answer a question using only verified quotes.

Usage:
    python ask.py "What did the Head of Learning say about the vendor?"
    python ask.py "What did the incumbent change vendor conclude about structure?"

Returns cited quotes when the interviews contain the answer.
Returns exactly: Not in the interviews. — when they don't.

Verification (dual):
  1. Per-candidate: for each candidate whose text appears in the answer,
     verify it against the specific source file it was attributed to.
  2. Quoted-string: extract every "..." segment of 3+ words from the answer,
     attribute to a candidate file, verify against that file.
     Segments not found in source = FAIL.
If any check fails, a WARNING line is printed above the results.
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
    """
    Return up to top_n items ranked by word-overlap with the question.
    Searchable text includes quote, theme name, and speaker so that
    near-topic questions (e.g. mentioning a theme or speaker by name) score correctly.
    """
    q_words = set(re.findall(r"\w+", question.lower()))
    scored = []
    for item in items:
        searchable = " ".join([
            item.get("quote", ""),
            item.get("theme", ""),
            item.get("speaker", ""),
        ])
        i_words = set(re.findall(r"\w+", searchable.lower()))
        score = len(q_words & i_words)
        if score > 0:
            scored.append((score, item))
    scored.sort(key=lambda x: -x[0])
    return [item for _, item in scored[:top_n]]


def verify_cited_items(answer, candidates):
    """
    For each candidate, check whether its text (normalised) appears in the answer.
    If cited, verify against the specific source file recorded for that item.
    """
    norm_answer = normalise(answer)
    checks = []
    for item in candidates:
        norm_q = normalise(item["quote"])
        if norm_q not in norm_answer:
            continue
        ok, _, error = verify_quote(item["quote"], item["file"])
        checks.append({
            "quote": item["quote"],
            "speaker": item["speaker"],
            "file": item["file"],
            "passed": ok,
            "error": error,
        })
    return checks


def verify_quoted_strings(answer, candidates, all_source_files):
    """
    Extract every quoted segment of 3+ words from the answer.
    Attribute each to a candidate's file by substring match; fall back to
    checking all source files. Unmatched = FAIL.
    """
    raw_segments = re.findall(r'["“]([^"”]{5,})["”]', answer)
    # Filter to 3+ words only
    segments = [s for s in raw_segments if len(s.split()) >= 3]
    if not segments:
        return []

    results = []
    for seg in segments:
        norm_seg = normalise(seg)
        # Try to attribute to a candidate
        attributed_file = None
        attributed_speaker = None
        for item in candidates:
            norm_q = normalise(item["quote"])
            if norm_seg in norm_q or norm_q in norm_seg:
                attributed_file = item["file"]
                attributed_speaker = item["speaker"]
                break

        if attributed_file:
            ok, _, error = verify_quote(seg, attributed_file)
            results.append({
                "segment": seg,
                "file": attributed_file,
                "speaker": attributed_speaker,
                "passed": ok,
                "error": error,
                "source": "candidate-attributed",
            })
        else:
            # Not matched to any candidate — try all source files
            found_file = None
            for filepath in sorted(all_source_files):
                ok, _, _ = verify_quote(seg, filepath)
                if ok:
                    found_file = filepath
                    break
            if found_file:
                results.append({
                    "segment": seg,
                    "file": found_file,
                    "speaker": None,
                    "passed": True,
                    "source": "unattributed-found",
                })
            else:
                results.append({
                    "segment": seg,
                    "file": None,
                    "speaker": None,
                    "passed": False,
                    "error": "Not found in any source file",
                    "source": "not-in-source",
                })
    return results


def print_check_row(quote_or_seg, file_path, speaker, passed, error=None):
    status = "PASS" if passed else "FAIL"
    fname = Path(file_path).name if file_path else "???"
    who = f"[{speaker}]  " if speaker else ""
    snippet = quote_or_seg[:65] + ("..." if len(quote_or_seg) > 65 else "")
    print(f"  {status}  {who}{fname}")
    print(f"        '{snippet}'")
    if not passed and error:
        print(f"        ERROR: {error}")


def ask(question):
    items = load_verified_quotes()
    candidates = keyword_match(question, items)

    if not candidates:
        print("Not in the interviews.")
        return "Not in the interviews."

    all_source_files = sorted({item["file"] for item in items})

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

    answer = next(block.text for block in response.content if block.type == "text").strip()
    print(answer)

    # Run both verification checks
    candidate_checks = verify_cited_items(answer, candidates)
    qs_checks = verify_quoted_strings(answer, candidates, all_source_files)

    total_failures = (
        sum(1 for c in candidate_checks if not c["passed"]) +
        sum(1 for c in qs_checks if not c["passed"])
    )
    if total_failures > 0:
        print(f"\nWARNING: {total_failures} verification failure(s) detected in answer")

    # --- Verification 1: per-candidate ---
    if candidate_checks:
        p1 = sum(1 for c in candidate_checks if c["passed"])
        f1 = len(candidate_checks) - p1
        print(f"\n--- Per-candidate verification: {len(candidate_checks)} cited · "
              f"{p1} verified · {f1} failed ---")
        for c in candidate_checks:
            print_check_row(c["quote"], c["file"], c["speaker"],
                            c["passed"], c.get("error"))
    else:
        print("\n--- Per-candidate verification: no candidates cited verbatim ---")

    # --- Verification 2: quoted strings in answer (3+ words) ---
    if qs_checks:
        p2 = sum(1 for c in qs_checks if c["passed"])
        f2 = len(qs_checks) - p2
        print(f"\n--- Quoted-string verification: {len(qs_checks)} segment(s) · "
              f"{p2} verified · {f2} failed ---")
        for c in qs_checks:
            print_check_row(c["segment"], c["file"] or "???",
                            c.get("speaker"), c["passed"], c.get("error"))
    else:
        print("\n--- Quoted-string verification: no quoted segments (3+ words) in answer ---")

    return answer


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print('Usage: python ask.py "your question"')
        sys.exit(1)
    ask(" ".join(sys.argv[1:]))
