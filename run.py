"""
run.py — one command runs the full pipeline.

Usage:
    python run.py interviews/
    python run.py <any folder of .txt interview files>

Steps: extract -> verify -> matrix -> verification report.
"""
import sys
from pathlib import Path
from config import OUTPUT_DIR, INTERVIEWS_DIR, MIN_WORDS
from extract import extract_from_file
from verify import verify_all
from matrix import build_matrix


def run(interviews_dir):
    path = Path(interviews_dir)
    if not path.exists():
        print(f"Error: '{path}' not found")
        sys.exit(1)

    txt_files = sorted(path.glob("*.txt"))
    if not txt_files:
        print(f"No .txt files found in '{path}'")
        sys.exit(1)

    print(f"Found {len(txt_files)} file(s) in '{path}'\n")

    all_items = []
    all_skipped = []  # list of (filename, {text, line})

    for filepath in txt_files:
        print(f"Extracting: {filepath.name} ...", flush=True)
        items, skipped_items, speaker = extract_from_file(filepath)
        print(f"  -> {speaker}: {len(items)} item(s), {len(skipped_items)} skipped (<{MIN_WORDS} words)")
        all_items.extend(items)
        all_skipped.extend((filepath.name, s) for s in skipped_items)

    total_extracted = len(all_items)
    total_skipped = len(all_skipped)
    print(f"\nTotal extracted: {total_extracted}, total skipped: {total_skipped}")

    print("Verifying ...", flush=True)
    verified, failures = verify_all(all_items)

    print("Building matrix ...", flush=True)
    csv_path, md_path = build_matrix(verified)

    # Verification report
    report_lines = [
        "# Verification Report",
        f"\n{total_extracted} items extracted · "
        f"{len(verified)} verified word-for-word · "
        f"{len(failures)} failures",
        f"{total_skipped} items skipped (fewer than {MIN_WORDS} words)",
    ]

    if failures:
        report_lines.append("\n## Failures")
        for f in failures:
            report_lines.append(f"- [{f['speaker']}] {f['file']}: {f['error']}")

    if all_skipped:
        report_lines.append(f"\n## Skipped (1-{MIN_WORDS - 1} words)")
        for fname, s in all_skipped:
            report_lines.append(f"- [{fname}, line {s['line']}] '{s['text']}'")

    report = "\n".join(report_lines)
    OUTPUT_DIR.mkdir(exist_ok=True)
    (OUTPUT_DIR / "verification_report.md").write_text(report, encoding="utf-8")

    print("\n" + "=" * 60)
    print(report)
    print("=" * 60)
    print(f"\nOutputs written to '{OUTPUT_DIR}/'")

    # Print theme summary
    from collections import Counter
    theme_counts = Counter(item["theme"] for item in verified)
    print("\nTheme counts (by items in matrix):")
    for theme, count in theme_counts.most_common():
        print(f"  {count:3d}  {theme}")


if __name__ == "__main__":
    folder = sys.argv[1] if len(sys.argv) > 1 else str(INTERVIEWS_DIR)
    run(folder)
