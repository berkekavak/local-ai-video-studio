"""Print output/measurements.jsonl as a Markdown table.

Every recipe appends one line per job to output/measurements.jsonl: wall
time, peak VRAM and peak RAM. This turns the log into the kind of table that
is in docs/MEASUREMENTS.md, so you can publish numbers for your own machine.

    python tools/measurements_table.py
    python tools/measurements_table.py --file path/to/measurements.jsonl
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from config import OUTPUT_DIR  # noqa: E402


def describe(row: dict) -> tuple[str, str]:
    """(resolution, clip length) of one measurement."""
    if "width" in row:
        size = f"{row['width']}x{row['height']}"
    elif "resolution" in row:
        size = f"{row['resolution']}p"
    else:
        size = "-"
    if "takes" in row:
        return "audio only", f"{row['takes']} take{'s' if row['takes'] != 1 else ''}"
    if "frames" in row:
        length = f"{row['frames'] / 24:.1f} s ({row['frames']} frames)"
    elif "source_seconds" in row:
        length = f"{row['source_seconds']:.1f} s"
    else:
        length = "still image"
    return size, length


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--file", default=str(OUTPUT_DIR / "measurements.jsonl"))
    a = p.parse_args()
    rows = [json.loads(line) for line in Path(a.file).read_text(encoding="utf-8").splitlines()
            if line.strip()]
    print("| Recipe | Size | Clip length | Steps | Render time | Peak VRAM | Peak RAM | When |")
    print("|---|---|---|---|---|---|---|---|")
    for r in rows:
        size, length = describe(r)
        sec = r["seconds"]
        took = f"{sec / 60:.1f} min" if sec >= 90 else f"{sec:.0f} s"
        vram = f"{r['peak_vram_mb'] / 1024:.1f} GB" if r.get("peak_vram_mb") else "-"
        ram = f"{r['peak_ram_gb']:.1f} GB" if r.get("peak_ram_gb") else "-"
        print(f"| {r['recipe']} | {size} | {length} | {r.get('steps', '-')} | {took} | "
              f"{vram} | {ram} | {r['time'].replace('T', ' ')} |")


if __name__ == "__main__":
    main()
