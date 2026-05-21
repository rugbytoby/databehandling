from __future__ import annotations

import csv
import math
import re
from dataclasses import dataclass
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
REPORTS_DIR = ROOT / "reports" / "peem_prompt_evaluation_reports"
OUTPUT_DIR = REPORTS_DIR / "figures"
CSV_PATH = OUTPUT_DIR / "peem_pair_scores.csv"
CAPTIONS_PATH = OUTPUT_DIR / "peem_time_trend_captions.md"


@dataclass
class PairScore:
    group: str
    pair_label: str
    pair_number: int
    prompt_clarity_structure: float
    prompt_linguistic_quality: float
    prompt_fairness: float
    prompt_overall: float
    response_overall: float

    @property
    def progress(self) -> float:
        return 0.0


@dataclass
class SegmentStat:
    group: str
    first_avg: float
    middle_avg: float
    last_avg: float


def parse_decimal(value: str) -> float:
    return float(value.strip().replace(",", "."))


def rolling_mean(values: list[float], window: int = 3) -> list[float]:
    result: list[float] = []
    for index in range(len(values)):
        start = max(0, index - window + 1)
        slice_values = values[start : index + 1]
        result.append(sum(slice_values) / len(slice_values))
    return result


def average(values: list[float]) -> float:
    return sum(values) / len(values) if values else 0.0


def segment_values(values: list[float]) -> tuple[list[float], list[float], list[float]]:
    if not values:
        return [], [], []
    total = len(values)
    if total <= 3:
        return values[:1], values[1:2] or values[:1], values[-1:]
    if total <= 6:
        return values[:2], values[2:-2] or values[2:3], values[-2:]
    return values[:3], values[3:-3], values[-3:]


def interpolate_series(xs: list[float], ys: list[float], target_xs: list[float]) -> list[float]:
    if not xs or not ys or len(xs) != len(ys):
        raise ValueError("x and y series must be non-empty and of equal length.")
    if len(xs) == 1:
        return [ys[0] for _ in target_xs]

    result: list[float] = []
    cursor = 0
    for target in target_xs:
        while cursor < len(xs) - 2 and target > xs[cursor + 1]:
            cursor += 1
        left_x = xs[cursor]
        right_x = xs[cursor + 1]
        left_y = ys[cursor]
        right_y = ys[cursor + 1]
        if math.isclose(left_x, right_x):
            result.append(left_y)
            continue
        ratio = (target - left_x) / (right_x - left_x)
        result.append(left_y + ratio * (right_y - left_y))
    return result


def find_report_paths() -> list[Path]:
    return sorted(REPORTS_DIR.glob("**/Gruppe*_interaktioner_renset_peem_report.md"))


def extract_group_name(path: Path) -> str:
    match = re.match(r"(Gruppe\d+)_", path.name)
    if not match:
        raise ValueError(f"Could not extract group name from {path.name}")
    return match.group(1)


def parse_table_rows(path: Path) -> list[PairScore]:
    text = path.read_text(encoding="utf-8")
    marker = "### Pair-level score summary"
    if marker not in text:
        raise ValueError(f"No quantitative summary table found in {path}")
    section = text.split(marker, 1)[1]
    rows: list[PairScore] = []
    group = extract_group_name(path)

    for line in section.splitlines():
        if not line.startswith("| Pair "):
            if rows and line.startswith("## "):
                break
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if len(cells) != 12:
            continue
        pair_match = re.search(r"Pair\s+(\d+)", cells[0])
        if not pair_match:
            continue
        rows.append(
            PairScore(
                group=group,
                pair_label=cells[0],
                pair_number=int(pair_match.group(1)),
                prompt_clarity_structure=parse_decimal(cells[1]),
                prompt_linguistic_quality=parse_decimal(cells[2]),
                prompt_fairness=parse_decimal(cells[3]),
                prompt_overall=parse_decimal(cells[4]),
                response_overall=parse_decimal(cells[11]),
            )
        )
    if not rows:
        raise ValueError(f"No pair rows parsed from {path}")
    return rows


def write_csv(rows: list[PairScore]) -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    with CSV_PATH.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(
            [
                "group",
                "pair_label",
                "pair_number",
                "pair_index",
                "progress_pct",
                "prompt_clarity_structure",
                "prompt_linguistic_quality",
                "prompt_fairness",
                "prompt_overall",
                "response_overall",
                "prompt_moving_avg_3",
                "response_moving_avg_3",
            ]
        )
        grouped: dict[str, list[PairScore]] = {}
        for row in rows:
            grouped.setdefault(row.group, []).append(row)

        for group, group_rows in grouped.items():
            prompt_values = [row.prompt_overall for row in group_rows]
            response_values = [row.response_overall for row in group_rows]
            prompt_avg = rolling_mean(prompt_values)
            response_avg = rolling_mean(response_values)
            total = len(group_rows)
            for idx, row in enumerate(group_rows):
                progress_pct = 0.0 if total == 1 else round((idx / (total - 1)) * 100, 2)
                writer.writerow(
                    [
                        row.group,
                        row.pair_label,
                        row.pair_number,
                        idx + 1,
                        progress_pct,
                        f"{row.prompt_clarity_structure:.2f}",
                        f"{row.prompt_linguistic_quality:.2f}",
                        f"{row.prompt_fairness:.2f}",
                        f"{row.prompt_overall:.2f}",
                        f"{row.response_overall:.2f}",
                        f"{prompt_avg[idx]:.2f}",
                        f"{response_avg[idx]:.2f}",
                    ]
                )


def svg_header(width: int, height: int, title: str) -> list[str]:
    return [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        f"<title>{escape_xml(title)}</title>",
        '<style>',
        "text { font-family: Arial, Helvetica, sans-serif; fill: #1f2937; }",
        ".small { font-size: 12px; }",
        ".label { font-size: 14px; font-weight: 600; }",
        ".title { font-size: 20px; font-weight: 700; }",
        ".subtitle { font-size: 13px; fill: #4b5563; }",
        ".axis { stroke: #9ca3af; stroke-width: 1; }",
        ".grid { stroke: #e5e7eb; stroke-width: 1; }",
        ".panel { fill: #f8fafc; stroke: #d1d5db; stroke-width: 1; }",
        ".legend { font-size: 12px; }",
        "</style>",
        '<rect x="0" y="0" width="100%" height="100%" fill="#f3f4f6" />',
    ]


def escape_xml(value: str) -> str:
    return (
        value.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
        .replace("'", "&apos;")
    )


def polyline_path(points: list[tuple[float, float]]) -> str:
    if not points:
        return ""
    commands = [f"M {points[0][0]:.2f} {points[0][1]:.2f}"]
    commands.extend(f"L {x:.2f} {y:.2f}" for x, y in points[1:])
    return " ".join(commands)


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


def draw_axes(
    parts: list[str],
    left: float,
    top: float,
    width: float,
    height: float,
    x_ticks: list[tuple[float, str]],
    y_ticks: list[tuple[float, str]],
    x_min: float,
    x_max: float,
    y_min: float,
    y_max: float,
) -> None:
    parts.append(f'<rect class="panel" x="{left}" y="{top}" width="{width}" height="{height}" rx="8" />')
    for y_tick, label in y_ticks:
        _, y = map_point(0, y_tick, 0, 1, y_min, y_max, left, top, width, height)
        parts.append(f'<line class="grid" x1="{left}" y1="{y:.2f}" x2="{left + width}" y2="{y:.2f}" />')
        parts.append(f'<text class="small" x="{left - 10}" y="{y + 4:.2f}" text-anchor="end">{escape_xml(label)}</text>')
    for x_tick, label in x_ticks:
        x, _ = map_point(x_tick, y_min, x_min, x_max, y_min, y_max, left, top, width, height)
        parts.append(f'<line class="grid" x1="{x:.2f}" y1="{top}" x2="{x:.2f}" y2="{top + height}" />')
        parts.append(
            f'<text class="small" x="{x:.2f}" y="{top + height + 18}" text-anchor="middle">{escape_xml(label)}</text>'
        )
    parts.append(f'<line class="axis" x1="{left}" y1="{top + height}" x2="{left + width}" y2="{top + height}" />')
    parts.append(f'<line class="axis" x1="{left}" y1="{top}" x2="{left}" y2="{top + height}" />')


def add_legend(parts: list[str], items: list[tuple[str, str]], x: float, y: float) -> None:
    for index, (label, color) in enumerate(items):
        offset = index * 150
        parts.append(f'<line x1="{x + offset}" y1="{y}" x2="{x + offset + 24}" y2="{y}" stroke="{color}" stroke-width="3" />')
        parts.append(
            f'<text class="legend" x="{x + offset + 32}" y="{y + 4}" text-anchor="start">{escape_xml(label)}</text>'
        )


def add_box_legend(parts: list[str], items: list[tuple[str, str]], x: float, y: float, step: float = 190) -> None:
    for index, (label, color) in enumerate(items):
        offset = index * step
        parts.append(
            f'<rect x="{x + offset}" y="{y - 10}" width="18" height="12" fill="{color}" stroke="#6b7280" stroke-width="0.5" />'
        )
        parts.append(
            f'<text class="legend" x="{x + offset + 26}" y="{y}" text-anchor="start">{escape_xml(label)}</text>'
        )


def create_group_line_chart(group: str, rows: list[PairScore], output_path: Path) -> None:
    width, height = 920, 420
    left, top, chart_width, chart_height = 80, 80, 790, 260
    y_min, y_max = 1.0, 5.0
    x_values = list(range(1, len(rows) + 1))
    prompt_values = [row.prompt_overall for row in rows]
    response_values = [row.response_overall for row in rows]
    parts = svg_header(width, height, f"{group}: Prompt overall og Response overall over tid")
    parts.append(f'<text class="title" x="40" y="36">{escape_xml(group)}: Udvikling i kvalitet over forløbet</text>')
    parts.append(
        '<text class="subtitle" x="40" y="58">Kronologisk udvikling i PEEM-scorer. Blå = promptkvalitet, rød = svarkvalitet.</text>'
    )
    x_ticks = [(value, str(value)) for value in x_values]
    y_ticks = [(value, f"{value:.0f}") for value in range(1, 6)]
    draw_axes(parts, left, top, chart_width, chart_height, x_ticks, y_ticks, 1, max(x_values), y_min, y_max)

    for label, values, color in [
        ("Prompt overall", prompt_values, "#2563eb"),
        ("Response overall", response_values, "#dc2626"),
    ]:
        points = [
            map_point(x, y, 1, max(x_values), y_min, y_max, left, top, chart_width, chart_height)
            for x, y in zip(x_values, values, strict=True)
        ]
        parts.append(f'<path d="{polyline_path(points)}" fill="none" stroke="{color}" stroke-width="3" />')
        for point_x, point_y in points:
            parts.append(f'<circle cx="{point_x:.2f}" cy="{point_y:.2f}" r="3.5" fill="{color}" />')
    add_legend(parts, [("Prompt overall", "#2563eb"), ("Response overall", "#dc2626")], 110, 370)
    parts.append(f'<text class="small" x="720" y="370">Start: {prompt_values[0]:.2f} / {response_values[0]:.2f}</text>')
    parts.append(f'<text class="small" x="720" y="388">Slut: {prompt_values[-1]:.2f} / {response_values[-1]:.2f}</text>')
    parts.append("</svg>")
    output_path.write_text("\n".join(parts), encoding="utf-8")


def create_normalized_chart(grouped_rows: dict[str, list[PairScore]], output_path: Path) -> None:
    width, height = 980, 520
    left, top, chart_width, chart_height = 90, 90, 840, 340
    y_min, y_max = 1.0, 5.0
    target_xs = [index * 10 for index in range(11)]
    palette = {
        "Gruppe1": "#1d4ed8",
        "Gruppe2": "#059669",
        "Gruppe3": "#7c3aed",
        "Gruppe4": "#d97706",
        "Gruppe5": "#dc2626",
        "Gruppe6": "#0f766e",
    }

    parts = svg_header(width, height, "Normaliseret udvikling i prompt- og svarscore")
    parts.append(f'<text class="title" x="40" y="38">Normaliseret udvikling på tværs af grupper</text>')
    parts.append(
        '<text class="subtitle" x="40" y="60">Fuldt optrukket linje = response overall. Stiplet linje = prompt overall. Alle forløb er omsat til 0-100% af længden.</text>'
    )
    x_ticks = [(value, f"{value}%") for value in target_xs]
    y_ticks = [(value, f"{value:.0f}") for value in range(1, 6)]
    draw_axes(parts, left, top, chart_width, chart_height, x_ticks, y_ticks, 0, 100, y_min, y_max)

    for group, rows in grouped_rows.items():
        prompt_smooth = rolling_mean([row.prompt_overall for row in rows], 3)
        response_smooth = rolling_mean([row.response_overall for row in rows], 3)
        total = len(rows)
        xs = [0.0 if total == 1 else (idx / (total - 1)) * 100 for idx in range(total)]
        prompt_interp = interpolate_series(xs, prompt_smooth, target_xs)
        response_interp = interpolate_series(xs, response_smooth, target_xs)
        color = palette.get(group, "#374151")

        for values, opacity, dasharray in [
            (prompt_interp, "0.55", "6 4"),
            (response_interp, "1.0", None),
        ]:
            points = [
                map_point(x, y, 0, 100, y_min, y_max, left, top, chart_width, chart_height)
                for x, y in zip(target_xs, values, strict=True)
            ]
            dash = f' stroke-dasharray="{dasharray}"' if dasharray else ""
            parts.append(
                f'<path d="{polyline_path(points)}" fill="none" stroke="{color}" stroke-width="3" opacity="{opacity}"{dash} />'
            )

    legend_items = [(f"{group} response", palette.get(group, "#374151")) for group in grouped_rows]
    add_legend(parts, legend_items[:3], 110, 460)
    add_legend(parts, legend_items[3:], 560, 460)
    parts.append(
        '<text class="small" x="110" y="485">Stiplet linje = prompt overall, fuldt optrukket linje = response overall.</text>'
    )
    parts.append("</svg>")
    output_path.write_text("\n".join(parts), encoding="utf-8")


def create_average_normalized_chart(grouped_rows: dict[str, list[PairScore]], output_path: Path) -> None:
    width, height = 1120, 580
    left, top, chart_width, chart_height = 100, 90, 900, 350
    y_min, y_max = 1.0, 5.0
    target_xs = [index * 5 for index in range(21)]

    prompt_series: list[list[float]] = []
    response_series: list[list[float]] = []
    for rows in grouped_rows.values():
        total = len(rows)
        xs = [0.0 if total == 1 else (idx / (total - 1)) * 100 for idx in range(total)]
        prompt_values = [row.prompt_overall for row in rows]
        response_values = [row.response_overall for row in rows]
        prompt_series.append(interpolate_series(xs, prompt_values, target_xs))
        response_series.append(interpolate_series(xs, response_values, target_xs))

    avg_prompt = [average([series[idx] for series in prompt_series]) for idx in range(len(target_xs))]
    avg_response = [average([series[idx] for series in response_series]) for idx in range(len(target_xs))]
    overall_prompt_mean = average(avg_prompt)
    overall_response_mean = average(avg_response)

    parts = svg_header(width, height, "Gennemsnitlig udvikling i kvalitet over promptforløbet")
    parts.append('<text class="title" x="40" y="38">Gennemsnitlig udvikling i kvalitet over promptforløbet</text>')
    parts.append(
        '<text class="subtitle" x="40" y="60">Alle grupper er normaliseret til 0-100% af forløbet. Blå = promptkvalitet, rød = svarkvalitet.</text>'
    )
    x_ticks = [(value, f"{value}%") for value in range(0, 101, 10)]
    y_ticks = [(value, f"{value:.0f}") for value in range(1, 6)]
    draw_axes(parts, left, top, chart_width, chart_height, x_ticks, y_ticks, 0, 100, y_min, y_max)

    for value, color in [
        (overall_prompt_mean, "#2563eb"),
        (overall_response_mean, "#dc2626"),
    ]:
        _, y = map_point(0, value, 0, 100, y_min, y_max, left, top, chart_width, chart_height)
        parts.append(
            f'<line x1="{left}" y1="{y:.2f}" x2="{left + chart_width}" y2="{y:.2f}" stroke="{color}" stroke-width="2" stroke-dasharray="7 5" opacity="0.75" />'
        )

    for label, values, color in [
        ("Prompt overall", avg_prompt, "#2563eb"),
        ("Response overall", avg_response, "#dc2626"),
    ]:
        points = [
            map_point(x, y, 0, 100, y_min, y_max, left, top, chart_width, chart_height)
            for x, y in zip(target_xs, values, strict=True)
        ]
        parts.append(f'<path d="{polyline_path(points)}" fill="none" stroke="{color}" stroke-width="3" />')
        for point_x, point_y in points:
            parts.append(f'<circle cx="{point_x:.2f}" cy="{point_y:.2f}" r="3.5" fill="{color}" />')

    add_legend(parts, [("Prompt overall", "#2563eb"), ("Response overall", "#dc2626")], 130, 480)
    parts.append(
        f'<line x1="130" y1="504" x2="154" y2="504" stroke="#2563eb" stroke-width="2" stroke-dasharray="7 5" opacity="0.75" />'
    )
    parts.append('<text class="legend" x="162" y="508" text-anchor="start">Prompt-gennemsnit</text>')
    parts.append(
        f'<line x1="420" y1="504" x2="444" y2="504" stroke="#dc2626" stroke-width="2" stroke-dasharray="7 5" opacity="0.75" />'
    )
    parts.append('<text class="legend" x="452" y="508" text-anchor="start">Svar-gennemsnit</text>')
    parts.append(f'<text class="small" x="860" y="480">Start: {avg_prompt[0]:.2f} / {avg_response[0]:.2f}</text>')
    parts.append(f'<text class="small" x="860" y="498">Slut: {avg_prompt[-1]:.2f} / {avg_response[-1]:.2f}</text>')
    parts.append(f'<text class="small" x="860" y="516">Gns.: {overall_prompt_mean:.2f} / {overall_response_mean:.2f}</text>')
    parts.append("</svg>")
    output_path.write_text("\n".join(parts), encoding="utf-8")


def create_all_groups_prompt_only_chart(grouped_rows: dict[str, list[PairScore]], output_path: Path) -> None:
    width, height = 980, 520
    left, top, chart_width, chart_height = 90, 90, 840, 330
    y_min, y_max = 1.0, 5.0
    target_xs = [index * 5 for index in range(21)]
    palette = {
        "Gruppe1": "#e91e63",
        "Gruppe2": "#4caf50",
        "Gruppe3": "#2196f3",
        "Gruppe4": "#ff9800",
        "Gruppe5": "#795548",
        "Gruppe6": "#3f51b5",
    }

    parts = svg_header(width, height, "Promptkvalitet over tid for alle grupper")
    parts.append('<text class="title" x="40" y="38">Promptkvalitet over tid for alle grupper</text>')
    parts.append(
        '<text class="subtitle" x="40" y="60">Alle grupper er normaliseret til 0-100% af promptforløbet. Figuren viser kun `Prompt overall`.</text>'
    )
    x_ticks = [(value, f"{value}%") for value in range(0, 101, 10)]
    y_ticks = [(value, f"{value:.0f}") for value in range(1, 6)]
    draw_axes(parts, left, top, chart_width, chart_height, x_ticks, y_ticks, 0, 100, y_min, y_max)

    legend_items: list[tuple[str, str]] = []
    for group, rows in grouped_rows.items():
        total = len(rows)
        xs = [0.0 if total == 1 else (idx / (total - 1)) * 100 for idx in range(total)]
        prompt_values = [row.prompt_overall for row in rows]
        interp = interpolate_series(xs, prompt_values, target_xs)
        color = palette.get(group, "#374151")
        points = [
            map_point(x, y, 0, 100, y_min, y_max, left, top, chart_width, chart_height)
            for x, y in zip(target_xs, interp, strict=True)
        ]
        parts.append(f'<path d="{polyline_path(points)}" fill="none" stroke="{color}" stroke-width="3" />')
        for point_x, point_y in points:
            parts.append(f'<circle cx="{point_x:.2f}" cy="{point_y:.2f}" r="3" fill="{color}" />')
        legend_items.append((group.replace("Gruppe", "Gruppe "), color))

    add_box_legend(parts, legend_items[:3], 120, 455, 140)
    add_box_legend(parts, legend_items[3:], 550, 455, 140)
    parts.append("</svg>")
    output_path.write_text("\n".join(parts), encoding="utf-8")


def create_average_prompt_only_chart(grouped_rows: dict[str, list[PairScore]], output_path: Path) -> None:
    width, height = 980, 520
    left, top, chart_width, chart_height = 90, 90, 840, 330
    y_min, y_max = 1.0, 5.0
    target_xs = [index * 5 for index in range(21)]

    prompt_series: list[list[float]] = []
    for rows in grouped_rows.values():
        total = len(rows)
        xs = [0.0 if total == 1 else (idx / (total - 1)) * 100 for idx in range(total)]
        prompt_values = [row.prompt_overall for row in rows]
        prompt_series.append(interpolate_series(xs, prompt_values, target_xs))

    avg_prompt = [average([series[idx] for series in prompt_series]) for idx in range(len(target_xs))]
    overall_prompt_mean = average(avg_prompt)

    parts = svg_header(width, height, "Gennemsnitlig udvikling i promptkvalitet")
    parts.append('<text class="title" x="40" y="38">Gennemsnitlig udvikling i promptkvalitet</text>')
    parts.append(
        '<text class="subtitle" x="40" y="60">Alle grupper er normaliseret til 0-100% af promptforløbet. Figuren viser gennemsnitlig `Prompt overall`.</text>'
    )
    x_ticks = [(value, f"{value}%") for value in range(0, 101, 10)]
    y_ticks = [(value, f"{value:.0f}") for value in range(1, 6)]
    draw_axes(parts, left, top, chart_width, chart_height, x_ticks, y_ticks, 0, 100, y_min, y_max)

    _, mean_y = map_point(0, overall_prompt_mean, 0, 100, y_min, y_max, left, top, chart_width, chart_height)
    parts.append(
        f'<line x1="{left}" y1="{mean_y:.2f}" x2="{left + chart_width}" y2="{mean_y:.2f}" stroke="#2563eb" stroke-width="2" stroke-dasharray="7 5" opacity="0.75" />'
    )

    points = [
        map_point(x, y, 0, 100, y_min, y_max, left, top, chart_width, chart_height)
        for x, y in zip(target_xs, avg_prompt, strict=True)
    ]
    parts.append(f'<path d="{polyline_path(points)}" fill="none" stroke="#2563eb" stroke-width="3" />')
    for point_x, point_y in points:
        parts.append(f'<circle cx="{point_x:.2f}" cy="{point_y:.2f}" r="3.5" fill="#2563eb" />')

    add_legend(parts, [("Prompt overall", "#2563eb")], 120, 455)
    parts.append(
        '<line x1="300" y1="455" x2="324" y2="455" stroke="#2563eb" stroke-width="2" stroke-dasharray="7 5" opacity="0.75" />'
    )
    parts.append('<text class="legend" x="332" y="459" text-anchor="start">Prompt-gennemsnit</text>')
    parts.append(f'<text class="small" x="730" y="455">Start: {avg_prompt[0]:.2f}</text>')
    parts.append(f'<text class="small" x="730" y="473">Slut: {avg_prompt[-1]:.2f}</text>')
    parts.append(f'<text class="small" x="730" y="491">Gns.: {overall_prompt_mean:.2f}</text>')
    parts.append("</svg>")
    output_path.write_text("\n".join(parts), encoding="utf-8")


def create_average_prompt_criterion_chart(
    grouped_rows: dict[str, list[PairScore]],
    attribute: str,
    title: str,
    subtitle: str,
    legend_label: str,
    color: str,
    output_path: Path,
) -> None:
    width, height = 980, 520
    left, top, chart_width, chart_height = 90, 90, 840, 330
    y_min, y_max = 1.0, 5.0
    target_xs = [index * 5 for index in range(21)]

    criterion_series: list[list[float]] = []
    for rows in grouped_rows.values():
        total = len(rows)
        xs = [0.0 if total == 1 else (idx / (total - 1)) * 100 for idx in range(total)]
        values = [getattr(row, attribute) for row in rows]
        criterion_series.append(interpolate_series(xs, values, target_xs))

    avg_values = [average([series[idx] for series in criterion_series]) for idx in range(len(target_xs))]
    overall_mean = average(avg_values)

    parts = svg_header(width, height, title)
    parts.append(f'<text class="title" x="40" y="38">{escape_xml(title)}</text>')
    parts.append(f'<text class="subtitle" x="40" y="60">{escape_xml(subtitle)}</text>')
    x_ticks = [(value, f"{value}%") for value in range(0, 101, 10)]
    y_ticks = [(value, f"{value:.0f}") for value in range(1, 6)]
    draw_axes(parts, left, top, chart_width, chart_height, x_ticks, y_ticks, 0, 100, y_min, y_max)

    _, mean_y = map_point(0, overall_mean, 0, 100, y_min, y_max, left, top, chart_width, chart_height)
    parts.append(
        f'<line x1="{left}" y1="{mean_y:.2f}" x2="{left + chart_width}" y2="{mean_y:.2f}" stroke="{color}" stroke-width="2" stroke-dasharray="7 5" opacity="0.75" />'
    )

    points = [
        map_point(x, y, 0, 100, y_min, y_max, left, top, chart_width, chart_height)
        for x, y in zip(target_xs, avg_values, strict=True)
    ]
    parts.append(f'<path d="{polyline_path(points)}" fill="none" stroke="{color}" stroke-width="3" />')
    for point_x, point_y in points:
        parts.append(f'<circle cx="{point_x:.2f}" cy="{point_y:.2f}" r="3.5" fill="{color}" />')

    add_legend(parts, [(legend_label, color)], 120, 455)
    parts.append(
        f'<line x1="330" y1="455" x2="354" y2="455" stroke="{color}" stroke-width="2" stroke-dasharray="7 5" opacity="0.75" />'
    )
    parts.append('<text class="legend" x="362" y="459" text-anchor="start">Gennemsnit</text>')
    parts.append(f'<text class="small" x="730" y="455">Start: {avg_values[0]:.2f}</text>')
    parts.append(f'<text class="small" x="730" y="473">Slut: {avg_values[-1]:.2f}</text>')
    parts.append(f'<text class="small" x="730" y="491">Gns.: {overall_mean:.2f}</text>')
    parts.append("</svg>")
    output_path.write_text("\n".join(parts), encoding="utf-8")


def build_segment_stats(grouped_rows: dict[str, list[PairScore]], attribute: str) -> list[SegmentStat]:
    stats: list[SegmentStat] = []
    for group, rows in grouped_rows.items():
        values = [getattr(row, attribute) for row in rows]
        first, middle, last = segment_values(values)
        stats.append(
            SegmentStat(
                group=group,
                first_avg=average(first),
                middle_avg=average(middle),
                last_avg=average(last),
            )
        )
    return stats


def create_segment_bar_chart(stats: list[SegmentStat], title: str, subtitle: str, output_path: Path) -> None:
    width, height = 980, 520
    left, top, chart_width, chart_height = 90, 90, 840, 330
    y_min, y_max = 1.0, 5.0
    bar_width = 32
    colors = [
        ("Sektion 1", "#1f77b4"),
        ("Sektion 2", "#ff7f0e"),
        ("Sektion 3", "#2ca02c"),
    ]

    parts = svg_header(width, height, title)
    parts.append(f'<text class="title" x="40" y="38">{escape_xml(title)}</text>')
    parts.append(f'<text class="subtitle" x="40" y="60">{escape_xml(subtitle)}</text>')
    y_ticks = [(value, f"{value:.0f}") for value in range(1, 6)]
    x_ticks = []
    draw_axes(parts, left, top, chart_width, chart_height, x_ticks, y_ticks, 0, len(stats), y_min, y_max)

    group_spacing = chart_width / len(stats)
    for index, item in enumerate(stats):
        group_center = left + (index + 0.5) * group_spacing
        values = [item.first_avg, item.middle_avg, item.last_avg]
        x_positions = [group_center - 48, group_center, group_center + 48]
        for x_pos, value, (_, color) in zip(x_positions, values, colors, strict=True):
            _, y = map_point(0, value, 0, 1, y_min, y_max, 0, top, 1, chart_height)
            bar_height = (top + chart_height) - y
            parts.append(
                f'<rect x="{x_pos - bar_width / 2:.2f}" y="{y:.2f}" width="{bar_width}" height="{bar_height:.2f}" fill="{color}" opacity="0.95" />'
            )
            parts.append(
                f'<text class="small" x="{x_pos:.2f}" y="{y - 6:.2f}" text-anchor="middle">{value:.2f}</text>'
            )
        parts.append(
            f'<text class="label" x="{group_center:.2f}" y="{top + chart_height + 28}" text-anchor="middle">{escape_xml(item.group.replace("Gruppe", "Gruppe "))}</text>'
        )

    add_box_legend(parts, colors, 145, 455)
    parts.append("</svg>")
    output_path.write_text("\n".join(parts), encoding="utf-8")


def create_percent_change_chart(stats: list[SegmentStat], title: str, subtitle: str, output_path: Path) -> None:
    width, height = 980, 520
    left, top, chart_width, chart_height = 90, 90, 840, 330
    x_values = [0, 1, 2]
    x_labels = ["Sektion 1", "Sektion 2", "Sektion 3"]
    palette = {
        "Gruppe1": "#e91e63",
        "Gruppe2": "#4caf50",
        "Gruppe3": "#2196f3",
        "Gruppe4": "#ff9800",
        "Gruppe5": "#795548",
        "Gruppe6": "#3f51b5",
    }

    all_pct_values: list[float] = []
    pct_data: dict[str, list[float]] = {}
    for item in stats:
        baseline = item.first_avg
        if math.isclose(baseline, 0.0):
            series = [0.0, 0.0, 0.0]
        else:
            series = [
                0.0,
                ((item.middle_avg - baseline) / baseline) * 100,
                ((item.last_avg - baseline) / baseline) * 100,
            ]
        pct_data[item.group] = series
        all_pct_values.extend(series)

    y_min = math.floor((min(all_pct_values) - 5) / 10) * 10
    y_max = math.ceil((max(all_pct_values) + 5) / 10) * 10

    parts = svg_header(width, height, title)
    parts.append(f'<text class="title" x="40" y="38">{escape_xml(title)}</text>')
    parts.append(f'<text class="subtitle" x="40" y="60">{escape_xml(subtitle)}</text>')
    x_ticks = list(zip(x_values, x_labels, strict=True))
    y_ticks = [(value, f"{value:.0f}%") for value in range(int(y_min), int(y_max) + 1, 20)]
    draw_axes(parts, left, top, chart_width, chart_height, x_ticks, y_ticks, 0, 2, y_min, y_max)

    if y_min < 0 < y_max:
        _, zero_y = map_point(0, 0, 0, 2, y_min, y_max, left, top, chart_width, chart_height)
        parts.append(f'<line x1="{left}" y1="{zero_y:.2f}" x2="{left + chart_width}" y2="{zero_y:.2f}" stroke="#6b7280" stroke-width="1.5" />')

    for group, values in pct_data.items():
        color = palette.get(group, "#374151")
        points = [
            map_point(x, y, 0, 2, y_min, y_max, left, top, chart_width, chart_height)
            for x, y in zip(x_values, values, strict=True)
        ]
        parts.append(f'<path d="{polyline_path(points)}" fill="none" stroke="{color}" stroke-width="3" />')
        for point_x, point_y, value in zip([p[0] for p in points], [p[1] for p in points], values, strict=True):
            parts.append(f'<circle cx="{point_x:.2f}" cy="{point_y:.2f}" r="4" fill="{color}" />')
            parts.append(f'<text class="small" x="{point_x:.2f}" y="{point_y - 8:.2f}" text-anchor="middle">{value:.0f}%</text>')

    legend_items = [(group.replace("Gruppe", "Gruppe "), palette.get(group, "#374151")) for group in pct_data]
    add_box_legend(parts, legend_items[:3], 120, 455, 140)
    add_box_legend(parts, legend_items[3:], 550, 455, 140)
    parts.append("</svg>")
    output_path.write_text("\n".join(parts), encoding="utf-8")


def write_captions(grouped_rows: dict[str, list[PairScore]]) -> None:
    lines = ["# Figurtekster til tidsanalyse", ""]
    lines.append(
        "Figurerne viser udviklingen i `Prompt overall` og `Response overall` for hver gruppe i kronologisk rækkefølge samt i en normaliseret sammenligning på tværs af forløb."
    )
    lines.append("")
    for group, rows in grouped_rows.items():
        prompt_values = [row.prompt_overall for row in rows]
        response_values = [row.response_overall for row in rows]
        prompt_delta = prompt_values[-1] - prompt_values[0]
        response_delta = response_values[-1] - response_values[0]
        lines.append(f"## {group}")
        lines.append(
            f"- Rå udvikling: prompten går fra {prompt_values[0]:.2f} til {prompt_values[-1]:.2f}, mens svaret går fra {response_values[0]:.2f} til {response_values[-1]:.2f}."
        )
        lines.append(
            f"- Nettoudvikling: prompt {prompt_delta:+.2f} point, response {response_delta:+.2f} point over forløbet."
        )
        lines.append(
            "- Brug figuren til at vurdere, om forbedringer sker gradvist, i spring, eller gennem vekslende op- og nedture."
        )
        lines.append("")
    CAPTIONS_PATH.write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    report_paths = find_report_paths()
    grouped_rows = {extract_group_name(path): parse_table_rows(path) for path in report_paths}
    all_rows = [row for rows in grouped_rows.values() for row in rows]
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    write_csv(all_rows)

    for group, rows in grouped_rows.items():
        create_group_line_chart(group, rows, OUTPUT_DIR / f"{group.lower()}_time_series_raw.svg")

    create_normalized_chart(grouped_rows, OUTPUT_DIR / "all_groups_normalized_time_series.svg")
    create_average_normalized_chart(grouped_rows, OUTPUT_DIR / "average_prompt_response_normalized.svg")
    create_all_groups_prompt_only_chart(grouped_rows, OUTPUT_DIR / "all_groups_prompt_over_time.svg")
    create_average_prompt_only_chart(grouped_rows, OUTPUT_DIR / "average_prompt_over_time.svg")
    create_average_prompt_criterion_chart(
        grouped_rows,
        "prompt_clarity_structure",
        "Gennemsnitlig udvikling i clarity and structure",
        "Alle grupper er normaliseret til 0-100% af promptforløbet. Figuren viser gennemsnitlig promptscore for clarity and structure.",
        "Clarity and structure",
        "#2563eb",
        OUTPUT_DIR / "average_clarity_structure_over_time.svg",
    )
    create_average_prompt_criterion_chart(
        grouped_rows,
        "prompt_linguistic_quality",
        "Gennemsnitlig udvikling i linguistic quality",
        "Alle grupper er normaliseret til 0-100% af promptforløbet. Figuren viser gennemsnitlig promptscore for linguistic quality.",
        "Linguistic quality",
        "#d97706",
        OUTPUT_DIR / "average_linguistic_quality_over_time.svg",
    )
    create_average_prompt_criterion_chart(
        grouped_rows,
        "prompt_fairness",
        "Gennemsnitlig udvikling i fairness",
        "Alle grupper er normaliseret til 0-100% af promptforløbet. Figuren viser gennemsnitlig promptscore for fairness.",
        "Fairness",
        "#059669",
        OUTPUT_DIR / "average_fairness_over_time.svg",
    )
    create_all_prompt_criteria_combined_chart(
        grouped_rows,
        OUTPUT_DIR / "average_all_prompt_criteria_combined.svg",
    )
    prompt_stats = build_segment_stats(grouped_rows, "prompt_overall")
    response_stats = build_segment_stats(grouped_rows, "response_overall")
    if prompt_stats:
        create_segment_bar_chart(
            prompt_stats,
            "Promptkvalitet pr. gruppe fordelt på tre sektioner",
            "Gennemsnitlig `Prompt overall` fordelt på tre sektioner af hvert forløb.",
            OUTPUT_DIR / "prompt_quality_first_middle_last.svg",
        )
    if response_stats:
        create_segment_bar_chart(
            response_stats,
            "Svarkvalitet pr. gruppe fordelt på tre sektioner",
            "Gennemsnitlig `Response overall` fordelt på tre sektioner af hvert forløb.",
            OUTPUT_DIR / "response_quality_first_middle_last.svg",
        )
    if prompt_stats:
        create_percent_change_chart(
            prompt_stats,
            "Udvikling i promptkvalitet i procent pr. gruppe",
            "Sektion 1 fungerer som baseline (0%). Figuren viser ændringen i gennemsnitlig `Prompt overall`.",
            OUTPUT_DIR / "prompt_quality_percent_change.svg",
        )
    if response_stats:
        create_percent_change_chart(
            response_stats,
            "Udvikling i svarkvalitet i procent pr. gruppe",
            "Sektion 1 fungerer som baseline (0%). Figuren viser ændringen i gennemsnitlig `Response overall`.",
            OUTPUT_DIR / "response_quality_percent_change.svg",
        )
    write_captions(grouped_rows)


def create_all_prompt_criteria_combined_chart(grouped_rows: dict[str, list[PairScore]], output_path: Path) -> None:
    width, height = 1200, 580
    left, top, chart_width, chart_height = 120, 90, 950, 350
    y_min, y_max = 1.0, 5.0
    target_xs = [index * 5 for index in range(21)]

    clarity_series: list[list[float]] = []
    linguistic_series: list[list[float]] = []
    fairness_series: list[list[float]] = []
    
    for rows in grouped_rows.values():
        total = len(rows)
        xs = [0.0 if total == 1 else (idx / (total - 1)) * 100 for idx in range(total)]
        clarity_values = [row.prompt_clarity_structure for row in rows]
        linguistic_values = [row.prompt_linguistic_quality for row in rows]
        fairness_values = [row.prompt_fairness for row in rows]
        clarity_series.append(interpolate_series(xs, clarity_values, target_xs))
        linguistic_series.append(interpolate_series(xs, linguistic_values, target_xs))
        fairness_series.append(interpolate_series(xs, fairness_values, target_xs))

    avg_clarity = [average([series[idx] for series in clarity_series]) for idx in range(len(target_xs))]
    avg_linguistic = [average([series[idx] for series in linguistic_series]) for idx in range(len(target_xs))]
    avg_fairness = [average([series[idx] for series in fairness_series]) for idx in range(len(target_xs))]
    
    overall_clarity_mean = average(avg_clarity)
    overall_linguistic_mean = average(avg_linguistic)
    overall_fairness_mean = average(avg_fairness)

    parts = svg_header(width, height, "Alle tre promptkriterier - gennemsnitlig udvikling")
    parts.append('<text class="title" x="40" y="38">Alle tre promptkriterier - gennemsnitlig udvikling</text>')
    parts.append(
        '<text class="subtitle" x="40" y="60">Alle grupper er normaliseret til 0-100% af forløbet. Figuren viser gennemsnitlig udvikling for clarity and structure, linguistic quality og fairness.</text>'
    )
    x_ticks = [(value, f"{value}%") for value in range(0, 101, 10)]
    y_ticks = [(value, f"{value:.0f}") for value in range(1, 6)]
    draw_axes(parts, left, top, chart_width, chart_height, x_ticks, y_ticks, 0, 100, y_min, y_max)

    # Tegn gennemsnitslinjer
    for value, color in [
        (overall_clarity_mean, "#2563eb"),
        (overall_linguistic_mean, "#d97706"),
        (overall_fairness_mean, "#059669"),
    ]:
        _, y = map_point(0, value, 0, 100, y_min, y_max, left, top, chart_width, chart_height)
        parts.append(
            f'<line x1="{left}" y1="{y:.2f}" x2="{left + chart_width}" y2="{y:.2f}" stroke="{color}" stroke-width="2" stroke-dasharray="7 5" opacity="0.75" />'
        )

    # Tegn de tre kriterier
    for label, values, color in [
        ("Clarity and structure", avg_clarity, "#2563eb"),
        ("Linguistic quality", avg_linguistic, "#d97706"),
        ("Fairness", avg_fairness, "#059669"),
    ]:
        points = [
            map_point(x, y, 0, 100, y_min, y_max, left, top, chart_width, chart_height)
            for x, y in zip(target_xs, values, strict=True)
        ]
        parts.append(f'<path d="{polyline_path(points)}" fill="none" stroke="{color}" stroke-width="3" />')
        for point_x, point_y in points:
            parts.append(f'<circle cx="{point_x:.2f}" cy="{point_y:.2f}" r="3" fill="{color}" />')

    add_legend(
        parts,
        [("Clarity and structure", "#2563eb"), ("Linguistic quality", "#d97706"), ("Fairness", "#059669")],
        140,
        480,
    )
    
    parts.append(f'<text class="small" x="860" y="480">Clarity start: {avg_clarity[0]:.2f}, slut: {avg_clarity[-1]:.2f}</text>')
    parts.append(f'<text class="small" x="860" y="498">Linguistic start: {avg_linguistic[0]:.2f}, slut: {avg_linguistic[-1]:.2f}</text>')
    parts.append(f'<text class="small" x="860" y="516">Fairness start: {avg_fairness[0]:.2f}, slut: {avg_fairness[-1]:.2f}</text>')
    parts.append("</svg>")
    output_path.write_text("\n".join(parts), encoding="utf-8")


if __name__ == "__main__":
    main()
