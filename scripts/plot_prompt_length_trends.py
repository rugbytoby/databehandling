#!/usr/bin/env python3
from __future__ import annotations

import csv
import math
import re
from dataclasses import dataclass
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt


ROOT = Path(__file__).resolve().parent.parent
INPUT_DIR = ROOT / "rensede_interaktioner"
OUTPUT_ROOT = ROOT / "reports" / "peem_prompt_evaluation_reports" / "figures" / "prompt_length"
DATA_DIR = OUTPUT_ROOT / "data"
INDIVIDUAL_DIR = OUTPUT_ROOT / "individual_groups"
COMBINED_DIR = OUTPUT_ROOT / "combined_groups"
AVERAGE_DIR = OUTPUT_ROOT / "averages"
PROMPT_RANGE_DIR = OUTPUT_ROOT / "prompt_ranges"
PROMPT_RANGE_CHUNK_SIZE = 8

GROUP_ORDER = ["Gruppe1", "Gruppe2", "Gruppe3", "Gruppe4", "Gruppe5", "Gruppe6"]
PALETTE = {
    "Gruppe1": "#1d4ed8",
    "Gruppe2": "#059669",
    "Gruppe3": "#7c3aed",
    "Gruppe4": "#d97706",
    "Gruppe5": "#dc2626",
    "Gruppe6": "#0f766e",
}

PAIR_PATTERN = re.compile(
    r"Interaktion\s+(\d+)\s*\n"
    r"Person:\s*\n(.*?)\n"
    r"(?:Ventetid:.*?\n)?"
    r"LLM:\s*\n(.*?)(?=\nInteraktion\s+\d+\s*\n|\Z)",
    re.DOTALL | re.IGNORECASE,
)


@dataclass(frozen=True)
class PromptRecord:
    group: str
    prompt_number: int
    progress_pct: float
    prompt_chars: int


def parse_records() -> list[PromptRecord]:
    records: list[PromptRecord] = []

    for path in sorted(INPUT_DIR.glob("Gruppe*_interaktioner_renset.txt")):
        group = path.stem.split("_")[0]
        text = path.read_text(encoding="utf-8")
        matches = list(PAIR_PATTERN.finditer(text))
        complete_matches = [match for match in matches if match.group(2).strip() and match.group(3).strip()]

        total = len(complete_matches)
        if not total:
            continue

        for index, match in enumerate(complete_matches, start=1):
            prompt_text = match.group(2).replace("\r\n", "\n").strip()
            progress_pct = 0.0 if total == 1 else round(((index - 1) / (total - 1)) * 100, 2)
            records.append(
                PromptRecord(
                    group=group,
                    prompt_number=index,
                    progress_pct=progress_pct,
                    prompt_chars=len(prompt_text),
                )
            )

    if not records:
        raise ValueError("No prompt records could be parsed from the cleaned interaction files.")
    return records


def tick_values(y_max: int) -> list[int]:
    upper_tick = max(0, (y_max // 100) * 100)
    ticks = list(range(0, upper_tick + 1, 100))
    if not ticks or ticks[-1] != y_max:
        ticks.append(y_max)
    return ticks


def chart_y_max(values: list[int]) -> int:
    if not values:
        return 100
    return max(100, int(math.ceil(max(values) / 100.0)) * 100)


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


def save_figure(fig: plt.Figure, base_path: Path) -> None:
    base_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(base_path.with_suffix(".svg"), bbox_inches="tight")
    fig.savefig(base_path.with_suffix(".png"), bbox_inches="tight", dpi=220)


def prompt_range_label(start: int, end: int) -> str:
    return f"Prompt {start} til {end}"


def plot_prompt_range_tables(records: list[PromptRecord], grouped: dict[str, list[PromptRecord]]) -> None:
    max_prompt_number = max(record.prompt_number for record in records)

    for start in range(1, max_prompt_number + 1, PROMPT_RANGE_CHUNK_SIZE):
        end = min(start + PROMPT_RANGE_CHUNK_SIZE - 1, max_prompt_number)
        headers = ["Gruppe", "Antal prompts"] + [f"Prompt {number}" for number in range(start, end + 1)]

        rows: list[list[str]] = []
        for group in GROUP_ORDER:
            group_rows = grouped[group]
            prompt_lookup = {row.prompt_number: row.prompt_chars for row in group_rows}
            rows.append(
                [
                    group.replace("Gruppe", "Gruppe "),
                    str(len(group_rows)),
                    *[str(prompt_lookup.get(number, "")) for number in range(start, end + 1)],
                ]
            )

        fig_width = max(12.0, 1.35 * len(headers))
        fig_height = 1.55 + 0.52 * len(rows)
        fig, ax = plt.subplots(figsize=(fig_width, fig_height))
        fig.patch.set_facecolor("#f8fafc")
        ax.set_axis_off()
        ax.set_title(
            f"Antal tegn pr. prompt for hver gruppe ({prompt_range_label(start, end)})",
            loc="left",
            fontsize=17,
            fontweight="bold",
            pad=16,
        )

        table = ax.table(
            cellText=rows,
            colLabels=headers,
            loc="center",
            cellLoc="center",
            colLoc="center",
        )
        table.auto_set_font_size(False)
        table.set_fontsize(10.5)
        table.scale(1.0, 1.55)

        header_color = "#0f294d"
        grid_color = "#d1d5db"
        for (row_idx, col_idx), cell in table.get_celld().items():
            cell.set_linewidth(0.8)
            cell.set_edgecolor(grid_color)
            if row_idx == 0:
                cell.set_facecolor(header_color)
                cell.get_text().set_color("white")
                cell.get_text().set_fontweight("bold")
            elif col_idx == 0:
                cell.set_facecolor("#eef2f7")
                cell.get_text().set_fontweight("bold")
            else:
                cell.set_facecolor("#ffffff")

        save_figure(fig, PROMPT_RANGE_DIR / f"prompt_length_{start:02d}_{end:02d}")
        plt.close(fig)


def write_summary_csv(records: list[PromptRecord]) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    csv_path = DATA_DIR / "prompt_length_summary.csv"

    with csv_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["group", "prompt_number", "progress_pct", "prompt_chars"])
        for record in records:
            writer.writerow([record.group, record.prompt_number, f"{record.progress_pct:.2f}", record.prompt_chars])


def grouped_records(records: list[PromptRecord]) -> dict[str, list[PromptRecord]]:
    grouped: dict[str, list[PromptRecord]] = {group: [] for group in GROUP_ORDER}
    for record in records:
        grouped.setdefault(record.group, []).append(record)
    return {group: grouped[group] for group in GROUP_ORDER if grouped.get(group)}


def style_axes(ax: plt.Axes, y_max: int, x_label: str) -> None:
    ax.set_xlabel(x_label)
    ax.set_ylabel("Tegn")
    ax.set_ylim(0, y_max)
    ax.set_yticks(tick_values(y_max))
    ax.grid(True, axis="y", color="#e5e7eb", linewidth=0.9)
    ax.grid(False, axis="x")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.set_facecolor("#ffffff")


def style_figure(fig: plt.Figure, title: str, subtitle: str, top: float = 0.86, bottom: float = 0.12) -> None:
    fig.suptitle(title, x=0.06, y=0.965, ha="left", fontsize=18, fontweight="bold")
    fig.text(0.06, 0.925, subtitle, ha="left", va="top", fontsize=10.5, color="#4b5563")
    fig.patch.set_facecolor("#f8fafc")
    fig.subplots_adjust(left=0.08, right=0.98, top=top, bottom=bottom)


def plot_individual_group(group: str, rows: list[PromptRecord], y_max: int) -> None:
    xs = [row.prompt_number for row in rows]
    ys = [row.prompt_chars for row in rows]

    tick_step = 1 if len(xs) <= 12 else 2 if len(xs) <= 24 else 5
    fig_width = max(12.5, len(xs) * 0.35)
    fig, ax = plt.subplots(figsize=(fig_width, 6.5))
    style_figure(
        fig,
        f"{group} - udvikling i promptlængde",
        "X-aksen viser promptnummeret, og y-aksen viser antal tegn i promptteksten.",
        top=0.84,
        bottom=0.14,
    )

    style_axes(ax, y_max, "Promptnummer")
    ax.plot(xs, ys, color=PALETTE.get(group, "#374151"), linewidth=2.4, marker="o", markersize=4.5)
    ax.set_xlim(1, max(xs))
    ax.set_xticks(list(range(1, max(xs) + 1, tick_step)))
    ax.tick_params(axis="x", labelrotation=0)

    save_figure(fig, INDIVIDUAL_DIR / f"{group.lower()}_prompt_length")
    plt.close(fig)


def plot_combined_group_chart(groups: list[str], grouped: dict[str, list[PromptRecord]], y_max: int, file_name: str, title: str) -> None:
    fig, ax = plt.subplots(figsize=(13.5, 7.0))
    style_figure(
        fig,
        title,
        "X-aksen er normaliseret til 0-100 % af hvert gruppes eget promptforløb.",
        top=0.84,
        bottom=0.18,
    )
    style_axes(ax, y_max, "Procent inde i promptforløbet")

    target_xs = list(range(0, 101))
    for group in groups:
        rows = grouped[group]
        xs = [row.progress_pct for row in rows]
        ys = [row.prompt_chars for row in rows]
        interp = interpolate_series(xs, ys, target_xs)
        ax.plot(target_xs, interp, color=PALETTE.get(group, "#374151"), linewidth=2.2, label=group.replace("Gruppe", "Gruppe "))

    ax.set_xlim(0, 100)
    ax.set_xticks([0, 25, 50, 75, 100])
    ax.legend(frameon=False, ncol=2, loc="lower center", bbox_to_anchor=(0.5, -0.24))
    save_figure(fig, COMBINED_DIR / file_name)
    plt.close(fig)


def plot_all_groups_with_average(grouped: dict[str, list[PromptRecord]], y_max: int) -> None:
    fig, ax = plt.subplots(figsize=(14.5, 7.4))
    style_figure(
        fig,
        "Alle grupper - udvikling i promptlængde",
        "De farvede linjer viser hver gruppe. Den stiplede linje viser gennemsnittet på tværs af grupperne over tid.",
        top=0.84,
        bottom=0.18,
    )
    style_axes(ax, y_max, "Procent inde i promptforløbet")

    target_xs = list(range(0, 101))
    interpolated_series: list[list[float]] = []

    for group in GROUP_ORDER:
        rows = grouped[group]
        xs = [row.progress_pct for row in rows]
        ys = [row.prompt_chars for row in rows]
        interp = interpolate_series(xs, ys, target_xs)
        interpolated_series.append(interp)
        ax.plot(target_xs, interp, color=PALETTE.get(group, "#374151"), linewidth=1.9, alpha=0.82, label=group.replace("Gruppe", "Gruppe "))

    averages = [sum(values) / len(values) for values in zip(*interpolated_series, strict=True)]
    ax.plot(target_xs, averages, color="#111827", linewidth=2.8, linestyle="--", label="Gennemsnit")
    ax.set_xlim(0, 100)
    ax.set_xticks([0, 25, 50, 75, 100])
    ax.legend(frameon=False, ncol=3, loc="lower center", bbox_to_anchor=(0.5, -0.24))
    save_figure(fig, COMBINED_DIR / "all_groups_with_average")
    plt.close(fig)


def plot_average_only(grouped: dict[str, list[PromptRecord]], y_max: int) -> None:
    fig, ax = plt.subplots(figsize=(13.2, 7.0))
    style_figure(
        fig,
        "Gennemsnitlig udvikling i promptlængde",
        "Linjen er beregnet som gennemsnittet af de seks gruppers normaliserede forløb.",
        top=0.84,
        bottom=0.14,
    )
    style_axes(ax, y_max, "Procent inde i promptforløbet")

    target_xs = list(range(0, 101))
    series = []
    for group in GROUP_ORDER:
        rows = grouped[group]
        xs = [row.progress_pct for row in rows]
        ys = [row.prompt_chars for row in rows]
        series.append(interpolate_series(xs, ys, target_xs))

    averages = [sum(values) / len(values) for values in zip(*series, strict=True)]
    y_max = chart_y_max([int(math.ceil(value)) for value in averages])
    ax.set_ylim(0, y_max)
    ax.set_yticks(tick_values(y_max))
    ax.plot(target_xs, averages, color="#111827", linewidth=3.0)
    ax.set_xlim(0, 100)
    ax.set_xticks([0, 25, 50, 75, 100])
    save_figure(fig, AVERAGE_DIR / "average_prompt_length")
    plt.close(fig)


def main() -> None:
    records = parse_records()
    grouped = grouped_records(records)
    write_summary_csv(records)
    plot_prompt_range_tables(records, grouped)

    for group in GROUP_ORDER:
        if group in grouped:
            group_y_max = chart_y_max([row.prompt_chars for row in grouped[group]])
            plot_individual_group(group, grouped[group], group_y_max)

    y_max_1_2_4_5 = chart_y_max([row.prompt_chars for group in ["Gruppe1", "Gruppe2", "Gruppe4", "Gruppe5"] for row in grouped[group]])
    plot_combined_group_chart(
        ["Gruppe1", "Gruppe2", "Gruppe4", "Gruppe5"],
        grouped,
        y_max_1_2_4_5,
        "group_1_2_4_5_prompt_length",
        "Grupperne 1, 2, 4 og 5 - udvikling i promptlængde",
    )
    y_max_3_6 = chart_y_max([row.prompt_chars for group in ["Gruppe3", "Gruppe6"] for row in grouped[group]])
    plot_combined_group_chart(
        ["Gruppe3", "Gruppe6"],
        grouped,
        y_max_3_6,
        "group_3_6_prompt_length",
        "Grupperne 3 og 6 - udvikling i promptlængde",
    )
    y_max_all = chart_y_max([row.prompt_chars for row in records])
    plot_all_groups_with_average(grouped, y_max_all)
    plot_average_only(grouped, y_max_all)


if __name__ == "__main__":
    main()