"""Create a descriptive PG-21 frame-hash plot from a private campaign report."""

from __future__ import annotations

import argparse
import json
from pathlib import Path


def make_svg(report_path: Path, output_path: Path) -> None:
    report = json.loads(report_path.read_text(encoding="utf-8"))
    if report.get("campaign_id") != "campaign-pg21-interior-128f-20261213":
        raise ValueError("unexpected campaign report")
    if report.get("simulated") is not False:
        raise ValueError("report must describe a real campaign")

    data: list[tuple[str, int]] = []
    for assignment in report["assignments"]:
        hashes = [
            ref.removeprefix("frame-sha256:")
            for ref in assignment["evidence_refs"]
            if ref.startswith("frame-sha256:")
        ]
        if len(hashes) != 4:
            raise ValueError("expected initial frame and three post-command frames")
        data.append((assignment["strategy"], len(set(hashes))))
    if {name for name, _ in data} != {"active", "passive", "random"}:
        raise ValueError("campaign must contain active, passive and random")

    colors = {"active": "#2463a6", "passive": "#68806b", "random": "#bd7b25"}
    bars = []
    for index, (name, count) in enumerate(sorted(data)):
        y = 108 + index * 54
        width = count * 88
        bars.append(
            f'<text x="24" y="{y + 22}" font-size="16">{name}</text>'
            f'<rect x="112" y="{y}" width="{width}" height="30" fill="{colors[name]}" />'
            f'<text x="{122 + width}" y="{y + 21}" font-size="15">{count}/4</text>'
        )
    svg = """<svg xmlns="http://www.w3.org/2000/svg" width="560" height="300" viewBox="0 0 560 300">
<rect width="100%" height="100%" fill="#fff"/>
<text x="24" y="34" font-family="Arial,sans-serif" font-size="19" font-weight="bold">PG-21: distinct RGB frame hashes</text>
<text x="24" y="62" font-family="Arial,sans-serif" font-size="13">Four checkpoints per branch: initial + after each of 3 commands</text>
""" + "\n".join(bars) + """
<text x="24" y="278" font-family="Arial,sans-serif" font-size="12">Descriptive only; not a step, movement, discovery or performance metric.</text>
</svg>
"""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(svg, encoding="utf-8")
    print(json.dumps({"output": str(output_path), "distinct_frame_hashes": dict(data)}))


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--report", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    make_svg(args.report, args.output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
