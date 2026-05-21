from __future__ import annotations

import math
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
INPUT_DIR = ROOT / "rensede_interaktioner"
OUTPUT_DIR = ROOT / "reports" / "peem_prompt_evaluation_reports" / "figures"

PAIR_PATTERN = re.compile(
    r"Interaktion\s+(\d+)\s*\n"
    r"Person:\s*\n(.*?)\n"
    r"(?:Ventetid:.*?\n)?"
    r"LLM:\s*\n(.*?)(?=\nInteraktion\s+\d+\s*\n|\Z)",
    re.DOTALL | re.IGNORECASE,
)

FILE_ATTACHMENT_RE = re.compile(r"\b\S+\.(?:png|jpg|jpeg|gif|webp|mp4|mov)\b", re.I)
ATTACHMENT_WORD_RE = re.compile(
    r"vedlagt|vedhæft|vedhoeft|uploadet|uploaded|skærmbillede|skørmbillede|screenshot|billederne kommer bagefter",
    re.I,
)
SELECTED_TOOL_RE = re.compile(r"Apply style changes to the selected element\(s\)|selected element", re.I)
DEICTIC_RE = re.compile(
    r"den røde cirkel|det der er inde i|når du trykker her|denne side|den her|det her|her får du|se vedlagt|ud fra det|der hvor der",
    re.I,
)


def svg_header(width: int, height: int, title: str) -> list[str]:
    return [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        f"<title>{escape_xml(title)}</title>",
        "<style>",
        "text { font-family: Arial, Helvetica, sans-serif; fill: #1f2937; }",
        ".title { font-size: 22px; font-weight: 700; }",
        ".subtitle { font-size: 13px; fill: #4b5563; }",
        ".label { font-size: 13px; }",
        ".small { font-size: 12px; fill: #4b5563; }",
        ".axis { stroke: #9ca3af; stroke-width: 1; }",
        ".grid { stroke: #e5e7eb; stroke-width: 1; }",
        ".panel { fill: #f8fafc; stroke: #d1d5db; stroke-width: 1; }",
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


def parse_counts() -> tuple[dict[str, dict[str, int]], dict[str, int]]:
    group_counts: dict[str, dict[str, int]] = {}
    overall = {"total": 0, "attachment": 0, "selected": 0, "deictic": 0, "any": 0}

    for path in sorted(INPUT_DIR.glob("Gruppe*_interaktioner_renset.txt")):
        group = path.stem.split("_")[0]
        group_counts[group] = {"total": 0, "attachment": 0, "selected": 0, "deictic": 0, "any": 0}
        text = path.read_text(encoding="utf-8")

        for match in PAIR_PATTERN.finditer(text):
            prompt = match.group(2).replace("\r\n", "\n").strip()
            response = match.group(3).replace("\r\n", "\n").strip()
            if not prompt or not response or response in {"[Tomt svar]", "[Intet svar - anmodning blev afbrudt]"}:
                continue

            has_attachment = bool(FILE_ATTACHMENT_RE.search(prompt) or ATTACHMENT_WORD_RE.search(prompt))
            has_selected = bool(SELECTED_TOOL_RE.search(prompt))
            has_deictic = bool(DEICTIC_RE.search(prompt))
            has_any = has_attachment or has_selected or has_deictic

            group_counts[group]["total"] += 1
            overall["total"] += 1

            for key, present in [
                ("attachment", has_attachment),
                ("selected", has_selected),
                ("deictic", has_deictic),
                ("any", has_any),
            ]:
                if present:
                    group_counts[group][key] += 1
                    overall[key] += 1

    return group_counts, overall


def create_pie_chart(overall: dict[str, int], output_path: Path) -> None:
    width, height = 980, 520
    cx, cy, radius = 280, 275, 120
    dependent = overall["any"]
    independent = overall["total"] - dependent
    values = [dependent, independent]
    labels = ["Kontekstafhængige prompts", "Øvrige prompts"]
    colors = ["#2563eb", "#d1d5db"]
    total = sum(values)

    parts = svg_header(width, height, "Andel kontekstafhængige prompts")
    parts.append('<text class="title" x="40" y="40">Andel kontekstafhængige prompts</text>')
    parts.append(
        '<text class="subtitle" x="40" y="62">En prompt er her kontekstafhængig, hvis den bruger vedhæftede filer, valgte UI-elementer eller tydeligt deiktiske henvisninger.</text>'
    )

    start_angle = -90.0
    for value, color in zip(values, colors, strict=True):
        angle = (value / total) * 360
        end_angle = start_angle + angle
        x1 = cx + radius * math.cos(math.radians(start_angle))
        y1 = cy + radius * math.sin(math.radians(start_angle))
        x2 = cx + radius * math.cos(math.radians(end_angle))
        y2 = cy + radius * math.sin(math.radians(end_angle))
        large_arc = 1 if angle > 180 else 0
        parts.append(
            f'<path d="M {cx} {cy} L {x1:.2f} {y1:.2f} A {radius} {radius} 0 {large_arc} 1 {x2:.2f} {y2:.2f} Z" fill="{color}" />'
        )
        start_angle = end_angle

    parts.append(f'<circle cx="{cx}" cy="{cy}" r="55" fill="#f3f4f6" />')
    parts.append(f'<text x="{cx}" y="{cy - 6}" text-anchor="middle" class="title" style="font-size:28px;">{dependent}</text>')
    parts.append(f'<text x="{cx}" y="{cy + 18}" text-anchor="middle" class="small">af {overall["total"]}</text>')

    legend_y = 180
    for idx, (label, value, color) in enumerate(zip(labels, values, colors, strict=True)):
        y = legend_y + idx * 80
        pct = (value / overall["total"]) * 100
        parts.append(f'<rect x="520" y="{y}" width="22" height="22" fill="{color}" />')
        parts.append(f'<text class="label" x="555" y="{y + 15}">{escape_xml(label)}</text>')
        parts.append(f'<text class="small" x="555" y="{y + 38}">{value} prompts ({pct:.1f} %)</text>')

    parts.append("</svg>")
    output_path.write_text("\n".join(parts), encoding="utf-8")


def create_type_bar_chart(overall: dict[str, int], output_path: Path) -> None:
    width, height = 980, 520
    left, top, chart_width, chart_height = 90, 100, 820, 300
    labels = [
        "Vedhæftede billeder/\nskærmbilleder/uploads",
        "Valgte UI-elementer\n i værktøjet",
        "Deiktiske/visuelt\n afhængige formuleringer",
    ]
    values = [overall["attachment"], overall["selected"], overall["deictic"]]
    colors = ["#2563eb", "#d97706", "#059669"]
    max_value = max(values) + 5

    parts = svg_header(width, height, "Former for kontekstafhængighed")
    parts.append('<text class="title" x="40" y="40">Former for kontekstafhængighed</text>')
    parts.append(
        '<text class="subtitle" x="40" y="62">Kategorierne overlapper. En prompt kan derfor tælle med i mere end én kategori.</text>'
    )
    parts.append(f'<rect class="panel" x="{left}" y="{top}" width="{chart_width}" height="{chart_height}" rx="8" />')

    for tick in range(0, max_value + 1, 5):
        y = top + chart_height - (tick / max_value) * chart_height
        parts.append(f'<line class="grid" x1="{left}" y1="{y:.2f}" x2="{left + chart_width}" y2="{y:.2f}" />')
        parts.append(f'<text class="small" x="{left - 12}" y="{y + 4:.2f}" text-anchor="end">{tick}</text>')

    bar_centers = [left + 150, left + 410, left + 670]
    bar_width = 90
    for label, value, color, center in zip(labels, values, colors, bar_centers, strict=True):
        bar_height = (value / max_value) * chart_height
        x = center - bar_width / 2
        y = top + chart_height - bar_height
        pct = (value / overall["total"]) * 100
        parts.append(f'<rect x="{x:.2f}" y="{y:.2f}" width="{bar_width}" height="{bar_height:.2f}" fill="{color}" />')
        parts.append(f'<text class="label" x="{center}" y="{y - 10:.2f}" text-anchor="middle">{value}</text>')
        parts.append(f'<text class="small" x="{center}" y="{y - 26:.2f}" text-anchor="middle">({pct:.1f} %)</text>')
        line1, line2 = label.split("\n")
        parts.append(f'<text class="small" x="{center}" y="{top + chart_height + 28}" text-anchor="middle">{escape_xml(line1)}</text>')
        parts.append(f'<text class="small" x="{center}" y="{top + chart_height + 44}" text-anchor="middle">{escape_xml(line2)}</text>')

    parts.append("</svg>")
    output_path.write_text("\n".join(parts), encoding="utf-8")


def create_group_bar_chart(group_counts: dict[str, dict[str, int]], output_path: Path) -> None:
    width, height = 980, 540
    left, top, chart_width, chart_height = 90, 100, 820, 320
    order = ["Gruppe1", "Gruppe4", "Gruppe5", "Gruppe2", "Gruppe6", "Gruppe3"]
    max_value = max(group_counts[group]["any"] for group in order) + 3
    bar_width = 90
    centers = [left + 80 + idx * 125 for idx in range(len(order))]
    colors = ["#2563eb", "#2563eb", "#2563eb", "#93c5fd", "#93c5fd", "#d1d5db"]

    parts = svg_header(width, height, "Kontekstafhængige prompts pr. gruppe")
    parts.append('<text class="title" x="40" y="40">Kontekstafhængige prompts pr. gruppe</text>')
    parts.append(
        '<text class="subtitle" x="40" y="62">En prompt tæller med, hvis den bruger vedhæftede filer, valgte UI-elementer eller tydeligt deiktiske henvisninger.</text>'
    )
    parts.append(f'<rect class="panel" x="{left}" y="{top}" width="{chart_width}" height="{chart_height}" rx="8" />')

    for tick in range(0, max_value + 1, 5):
        y = top + chart_height - (tick / max_value) * chart_height
        parts.append(f'<line class="grid" x1="{left}" y1="{y:.2f}" x2="{left + chart_width}" y2="{y:.2f}" />')
        parts.append(f'<text class="small" x="{left - 12}" y="{y + 4:.2f}" text-anchor="end">{tick}</text>')

    for center, group, color in zip(centers, order, colors, strict=True):
        value = group_counts[group]["any"]
        total = group_counts[group]["total"]
        pct = (value / total) * 100 if total else 0
        bar_height = (value / max_value) * chart_height if max_value else 0
        x = center - bar_width / 2
        y = top + chart_height - bar_height
        parts.append(f'<rect x="{x:.2f}" y="{y:.2f}" width="{bar_width}" height="{bar_height:.2f}" fill="{color}" />')
        parts.append(f'<text class="label" x="{center}" y="{y - 12:.2f}" text-anchor="middle">{value} / {total}</text>')
        parts.append(f'<text class="small" x="{center}" y="{y - 28:.2f}" text-anchor="middle">{pct:.1f} %</text>')
        parts.append(f'<text class="small" x="{center}" y="{top + chart_height + 28}" text-anchor="middle">{group.replace("Gruppe", "Gruppe ")}</text>')

    parts.append("</svg>")
    output_path.write_text("\n".join(parts), encoding="utf-8")


def main() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    group_counts, overall = parse_counts()
    create_pie_chart(overall, OUTPUT_DIR / "context_dependency_overall_pie.svg")
    create_type_bar_chart(overall, OUTPUT_DIR / "context_dependency_types_bar.svg")
    create_group_bar_chart(group_counts, OUTPUT_DIR / "context_dependency_by_group_bar.svg")


if __name__ == "__main__":
    main()
