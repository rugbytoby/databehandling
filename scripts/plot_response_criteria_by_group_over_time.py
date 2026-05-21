from __future__ import annotations

import math
import re
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REPORTS_DIR = ROOT / "reports" / "peem_prompt_evaluation_reports"
OUTPUT_DIR = REPORTS_DIR / "figures"

CRITERIA = [
    ("response_accuracy", "Accuracy", "accuracy"),
    ("response_coherence", "Coherence", "coherence"),
    ("response_relevance", "Relevance", "relevance"),
    ("response_objectivity", "Objectivity", "objectivity"),
    ("response_clarity", "Clarity", "clarity"),
    ("response_conciseness", "Conciseness", "conciseness"),
]

PALETTE = {
    "Gruppe1": "#1d4ed8",
    "Gruppe2": "#059669",
    "Gruppe3": "#7c3aed",
    "Gruppe4": "#d97706",
    "Gruppe5": "#dc2626",
    "Gruppe6": "#0f766e",
}

TARGET_XS = list(range(0, 101, 5))


@dataclass
class PairScore:
    group: str
    response_accuracy: float
    response_coherence: float
    response_relevance: float
    response_objectivity: float
    response_clarity: float
    response_conciseness: float


def parse_decimal(value: str) -> float:
    return float(value.strip().replace(",", "."))


def extract_group_name(path: Path) -> str:
    match = re.match(r"(Gruppe\d+)_", path.name)
    if not match:
        raise ValueError(f"Could not extract group name from {path.name}")
    return match.group(1)


def parse_rows(path: Path) -> list[PairScore]:
    text = path.read_text(encoding="utf-8")
    marker = "### Pair-level score summary"
    if marker not in text:
        raise ValueError(f"No summary table in {path}")
    section = text.split(marker, 1)[1]

    group = extract_group_name(path)
    rows: list[PairScore] = []

    for line in section.splitlines():
        if not line.startswith("| Pair "):
            if rows and line.startswith("## "):
                break
            continue

        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if len(cells) != 12:
            continue
        if not re.search(r"^Pair\s+\d+$", cells[0]):
            continue

        rows.append(
            PairScore(
                group=group,
                response_accuracy=parse_decimal(cells[5]),
                response_coherence=parse_decimal(cells[6]),
                response_relevance=parse_decimal(cells[7]),
                response_objectivity=parse_decimal(cells[8]),
                response_clarity=parse_decimal(cells[9]),
                response_conciseness=parse_decimal(cells[10]),
            )
        )

    if not rows:
        raise ValueError(f"No pair rows parsed from {path}")
    return rows


def interpolate_series(xs: list[float], ys: list[float], target_xs: list[float]) -> list[float]:
    if not xs or not ys or len(xs) != len(ys):
        raise ValueError("x and y series must be non-empty and equal length")
    if len(xs) == 1:
        return [ys[0] for _ in target_xs]

    out: list[float] = []
    cursor = 0
    for target in target_xs:
        while cursor < len(xs) - 2 and target > xs[cursor + 1]:
            cursor += 1
        x0, x1 = xs[cursor], xs[cursor + 1]
        y0, y1 = ys[cursor], ys[cursor + 1]
        if math.isclose(x0, x1):
            out.append(y0)
            continue
        ratio = (target - x0) / (x1 - x0)
        out.append(y0 + ratio * (y1 - y0))
    return out


def escape_xml(value: str) -> str:
    return (
        value.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
        .replace("'", "&apos;")
    )


def map_point(
    x_value: float,
    y_value: float,
    x_min: float,
    x_max: float,
    y_min: float,
    y_max: float,
    left: float,
    top: float,
    width: float,
    height: float,
) -> tuple[float, float]:
    x_ratio = 0.5 if math.isclose(x_max, x_min) else (x_value - x_min) / (x_max - x_min)
    y_ratio = 0.5 if math.isclose(y_max, y_min) else (y_value - y_min) / (y_max - y_min)
    x = left + (x_ratio * width)
    y = top + height - (y_ratio * height)
    return x, y


def polyline_path(points: list[tuple[float, float]]) -> str:
    if not points:
        return ""
    commands = [f"M {points[0][0]:.2f} {points[0][1]:.2f}"]
    commands.extend(f"L {x:.2f} {y:.2f}" for x, y in points[1:])
    return " ".join(commands)


def draw_panel_axes(parts: list[str], left: float, top: float, width: float, height: float, show_y_labels: bool = True) -> None:
    y_min, y_max = 1.0, 5.0
    parts.append(f'<rect class="panel" x="{left:.2f}" y="{top:.2f}" width="{width:.2f}" height="{height:.2f}" rx="8"/>')

    for y in [1, 2, 3, 4, 5]:
        _, py = map_point(0, y, 0, 100, y_min, y_max, left, top, width, height)
        parts.append(f'<line class="grid" x1="{left:.2f}" y1="{py:.2f}" x2="{left + width:.2f}" y2="{py:.2f}"/>')
        if show_y_labels:
            parts.append(f'<text class="tick" x="{left - 8:.2f}" y="{py + 4:.2f}" text-anchor="end">{y}</text>')

    for x in [0, 50, 100]:
        px, _ = map_point(x, 1, 0, 100, y_min, y_max, left, top, width, height)
        parts.append(f'<line class="grid" x1="{px:.2f}" y1="{top:.2f}" x2="{px:.2f}" y2="{top + height:.2f}"/>')

    parts.append(f'<line class="axis" x1="{left:.2f}" y1="{top + height:.2f}" x2="{left + width:.2f}" y2="{top + height:.2f}"/>')
    parts.append(f'<line class="axis" x1="{left:.2f}" y1="{top:.2f}" x2="{left:.2f}" y2="{top + height:.2f}"/>')
    parts.append(f'<text class="tick" x="{left:.2f}" y="{top + height + 22:.2f}" text-anchor="middle">0%</text>')
    parts.append(f'<text class="tick" x="{left + width / 2:.2f}" y="{top + height + 22:.2f}" text-anchor="middle">50%</text>')
    parts.append(f'<text class="tick" x="{left + width:.2f}" y="{top + height + 22:.2f}" text-anchor="middle">100%</text>')


def add_group_lines(parts: list[str], grouped_rows: dict[str, list[PairScore]], attr: str, left: float, top: float, width: float, height: float) -> None:
    for group, rows in grouped_rows.items():
        total = len(rows)
        xs = [0.0 if total == 1 else (i / (total - 1)) * 100 for i in range(total)]
        ys = [getattr(row_data, attr) for row_data in rows]
        interp = interpolate_series(xs, ys, TARGET_XS)
        points = [
            map_point(x, y, 0, 100, 1.0, 5.0, left, top, width, height)
            for x, y in zip(TARGET_XS, interp, strict=True)
        ]
        color = PALETTE.get(group, "#374151")
        parts.append(f'<path d="{polyline_path(points)}" fill="none" stroke="{color}" stroke-width="3"/>')


def add_legend(parts: list[str], y: float) -> None:
    legend_items = [(g.replace("Gruppe", "Gruppe "), c) for g, c in PALETTE.items()]
    start_x = 150
    step = 200
    for i, (label, color) in enumerate(legend_items):
        x = start_x + i * step
        parts.append(f'<line x1="{x}" y1="{y}" x2="{x + 34}" y2="{y}" stroke="{color}" stroke-width="4"/>')
        parts.append(f'<text class="legend" x="{x + 44}" y="{y + 6}">{escape_xml(label)}</text>')


def create_individual_chart(grouped_rows: dict[str, list[PairScore]], attr: str, label: str, slug: str) -> None:
    width, height = 1400, 760
    left, top, chart_width, chart_height = 120, 140, 1120, 500

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        "<style>",
        'text { font-family: "Segoe UI", "DejaVu Sans", Arial, sans-serif; fill: #1f2937; }',
        ".title { font-size: 34px; font-weight: 700; }",
        ".subtitle { font-size: 20px; fill: #374151; }",
        ".axis { stroke: #9ca3af; stroke-width: 2; }",
        ".grid { stroke: #e5e7eb; stroke-width: 1; }",
        ".tick { font-size: 16px; fill: #4b5563; }",
        ".panel { fill: #ffffff; stroke: #e5e7eb; stroke-width: 1; }",
        ".legend { font-size: 16px; }",
        "</style>",
        '<rect x="0" y="0" width="100%" height="100%" fill="#f9fafb"/>',
        f'<text class="title" x="60" y="60">Figur. Udvikling i {escape_xml(label)} over tid pr. gruppe</text>',
        '<text class="subtitle" x="60" y="92">Kurverne er normaliseret til 0-100% af gruppens forløb (n = 104 komplette prompt-respons-par).</text>',
    ]

    draw_panel_axes(parts, left, top, chart_width, chart_height)
    add_group_lines(parts, grouped_rows, attr, left, top, chart_width, chart_height)
    add_legend(parts, 705)
    parts.append("</svg>")

    output = OUTPUT_DIR / f"response_{slug}_by_group_over_time.svg"
    output.write_text("\n".join(parts), encoding="utf-8")


def create_three_panel_chart(grouped_rows: dict[str, list[PairScore]]) -> None:
    width, height = 1840, 760
    panel_w, panel_h = 500, 420
    x_positions = [90, 670, 1250]
    y_top = 190
    criteria = [
        ("response_relevance", "Relevance"),
        ("response_coherence", "Coherence"),
        ("response_clarity", "Clarity"),
    ]

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        "<style>",
        'text { font-family: "Segoe UI", "DejaVu Sans", Arial, sans-serif; fill: #1f2937; }',
        ".title { font-size: 34px; font-weight: 700; }",
        ".subtitle { font-size: 20px; fill: #374151; }",
        ".panelTitle { font-size: 24px; font-weight: 700; }",
        ".axis { stroke: #9ca3af; stroke-width: 2; }",
        ".grid { stroke: #e5e7eb; stroke-width: 1; }",
        ".tick { font-size: 16px; font-weight: 600; fill: #374151; }",
        ".avgline { stroke: #6b7280; stroke-width: 2; stroke-dasharray: 8 6; }",
        ".avglabel { font-size: 14px; font-weight: 600; fill: #4b5563; }",
        ".panel { fill: #ffffff; stroke: #e5e7eb; stroke-width: 1; }",
        ".legend { font-size: 16px; }",
        ".legendNote { font-size: 15px; fill: #4b5563; }",
        "</style>",
        '<rect x="0" y="0" width="100%" height="100%" fill="#f9fafb"/>',
        '<text class="title" x="60" y="60">Figur. Relevance, Coherence og Clarity over tid pr. gruppe</text>',
        '<text class="subtitle" x="60" y="92">Tre side-by-side grafer med normaliseret forløbstid (0-100%).</text>',
    ]

    for i, (attr, label) in enumerate(criteria):
        left = x_positions[i]
        parts.append(f'<text class="panelTitle" x="{left}" y="{y_top - 20}">{escape_xml(label)}</text>')
        draw_panel_axes(parts, left, y_top, panel_w, panel_h, show_y_labels=True)

        # Average score for the criterion across all groups/pairs
        all_values = [getattr(row_data, attr) for rows in grouped_rows.values() for row_data in rows]
        avg_value = sum(all_values) / len(all_values) if all_values else 0.0
        _, avg_y = map_point(0, avg_value, 0, 100, 1.0, 5.0, left, y_top, panel_w, panel_h)
        parts.append(f'<line class="avgline" x1="{left:.2f}" y1="{avg_y:.2f}" x2="{left + panel_w:.2f}" y2="{avg_y:.2f}"/>')
        parts.append(f'<text class="avglabel" x="{left + panel_w - 6:.2f}" y="{avg_y - 8:.2f}" text-anchor="end">Gns. {avg_value:.2f}</text>')

        add_group_lines(parts, grouped_rows, attr, left, y_top, panel_w, panel_h)

    add_legend(parts, 705)
    parts.append('<text class="legendNote" x="150" y="732">Stiplet linje = gennemsnit for det viste kriterium.</text>')
    parts.append("</svg>")

    output = OUTPUT_DIR / "response_relevance_coherence_clarity_by_group_over_time.svg"
    output.write_text("\n".join(parts), encoding="utf-8")


def main() -> None:
    report_paths = sorted(REPORTS_DIR.glob("Gruppe*_interaktioner_renset_peem_report.md"))
    grouped_rows = {extract_group_name(path): parse_rows(path) for path in report_paths}
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    for attr, label, slug in CRITERIA:
        create_individual_chart(grouped_rows, attr, label, slug)
    create_three_panel_chart(grouped_rows)


if __name__ == "__main__":
    main()
