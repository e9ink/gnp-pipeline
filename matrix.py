"""
matrix.py — build the evidence matrix from verified quotes.

Outputs:
  output/evidence_matrix.csv  — flat table, one row per verified item
  output/evidence_matrix.md   — grouped by theme, sorted by item count desc
"""
import csv
from pathlib import Path
from collections import defaultdict
from config import OUTPUT_DIR


def build_matrix(verified_items):
    OUTPUT_DIR.mkdir(exist_ok=True)

    # --- CSV ---
    csv_path = OUTPUT_DIR / "evidence_matrix.csv"
    fields = ["theme", "quote", "speaker", "file", "line", "type", "embedded_quote"]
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

    # Sort themes by item count descending
    sorted_themes = sorted(by_theme.keys(), key=lambda t: -len(by_theme[t]))

    for theme in sorted_themes:
        items = by_theme[theme]
        speakers = set(i["speaker"] for i in items)
        dq_count = sum(1 for i in items if i["type"] == "direct_quote")
        nwq_count = sum(1 for i in items if i["type"] == "note_with_quote")

        single_flag = "  ⚠️ single speaker" if len(speakers) == 1 else ""
        md_lines.append(f"\n## {theme}{single_flag}\n")

        meta_parts = [f"{len(items)} item(s)", f"{len(speakers)} distinct speaker(s)"]
        if dq_count:
            meta_parts.append(f"{dq_count} direct quote(s)")
        if nwq_count:
            meta_parts.append(f"{nwq_count} note(s) with quote")
        md_lines.append(f"*{' · '.join(meta_parts)}*\n")

        for item in items:
            fname = Path(item["file"]).name
            md_lines.append(
                f"- **[{item['speaker']}]** `{item['type']}` "
                f"({fname}, line {item['line']})"
            )
            md_lines.append(f"  {item['quote']}")
            embedded = item.get("embedded_quote", "")
            if embedded:
                md_lines.append(f"  *embedded: \"{embedded}\"*")
            md_lines.append("")

    md_path = OUTPUT_DIR / "evidence_matrix.md"
    md_path.write_text("\n".join(md_lines), encoding="utf-8")

    return csv_path, md_path
