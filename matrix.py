"""
matrix.py — build the evidence matrix from verified quotes.

Outputs:
  output/evidence_matrix.csv  — flat table, one row per verified item
  output/evidence_matrix.md   — grouped by theme, single-speaker themes flagged
"""
import csv
from pathlib import Path
from collections import defaultdict
from config import OUTPUT_DIR


def build_matrix(verified_items):
    OUTPUT_DIR.mkdir(exist_ok=True)

    # --- CSV ---
    csv_path = OUTPUT_DIR / "evidence_matrix.csv"
    fields = ["theme", "quote", "speaker", "file", "line", "type"]
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        for item in verified_items:
            writer.writerow({k: item.get(k, "") for k in fields})

    # --- Markdown ---
    by_theme = defaultdict(list)
    for item in verified_items:
        by_theme[item["theme"]].append(item)

    md_lines = ["# GNP Foundation — Evidence Matrix\n"]

    for theme in sorted(by_theme.keys()):
        items = by_theme[theme]
        speakers = set(i["speaker"] for i in items)
        # Flag themes where only one speaker contributes evidence
        single_flag = "  ⚠️ single speaker" if len(speakers) == 1 else ""
        md_lines.append(f"\n## {theme}{single_flag}\n")
        md_lines.append(f"*{len(items)} item(s) · {len(speakers)} distinct speaker(s)*\n")
        for item in items:
            fname = Path(item["file"]).name
            md_lines.append(
                f"- **[{item['speaker']}]** `{item['type']}` "
                f"({fname}, line {item['line']})"
            )
            md_lines.append(f"  {item['quote']}\n")

    md_path = OUTPUT_DIR / "evidence_matrix.md"
    md_path.write_text("\n".join(md_lines), encoding="utf-8")

    return csv_path, md_path
