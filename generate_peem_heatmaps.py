#!/usr/bin/env python3
"""Generate 9 SVG heatmaps, one per PEEM criterion, with groups on y-axis and prompt numbers on x-axis."""

import re
from pathlib import Path
import pandas as pd
import seaborn as sns
import matplotlib
matplotlib.use('Agg')  # Non-interactive backend
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parent
REPORTS_DIR = ROOT / "reports" / "peem_prompt_evaluation_reports" / "figures" / "Peem reporter"
OUTPUT_DIR = ROOT / "reports" / "peem_prompt_evaluation_reports" / "figures"
CSV_PATH = OUTPUT_DIR / "07_data_og_notater" / "peem_pair_scores.csv"

# The 9 PEEM criteria (3 prompt + 6 response)
PROMPT_CRITERIA = {
    "Clarity and Structure": "prompt_clarity_structure",
    "Linguistic Quality": "prompt_linguistic_quality",
    "Fairness": "prompt_fairness",
}

RESPONSE_CRITERIA = {
    "Accuracy": "response_accuracy",
    "Coherence": "response_coherence",
    "Relevance": "response_relevance",
    "Objectivity": "response_objectivity",
    "Clarity": "response_clarity",
    "Conciseness": "response_conciseness",
}

CRITERIA_COLUMNS = {**PROMPT_CRITERIA, **RESPONSE_CRITERIA}

def load_prompt_data() -> pd.DataFrame:
    """Load prompt criteria data from CSV."""
    df = pd.read_csv(CSV_PATH)
    return df

def extract_response_criteria_from_reports() -> pd.DataFrame:
    """Extract response criteria from markdown reports."""
    report_paths = sorted(REPORTS_DIR.glob("Gruppe*_peem_report.md"))
    rows = []
    
    for report_path in report_paths:
        text = report_path.read_text(encoding="utf-8")
        match = re.match(r"(Gruppe\d+)_", report_path.name)
        group = match.group(1) if match else "Unknown"
        
        # Find the pair-level score summary table
        marker = "### Pair-level score summary"
        if marker not in text:
            continue
        
        section = text.split(marker, 1)[1]
        pair_num = 1
        
        for line in section.splitlines():
            if not line.startswith("| Pair "):
                if pair_num > 1 and line.startswith("## "):
                    break
                continue
            
            cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
            if len(cells) < 11:
                continue
            
            # Columns: 0=Pair, 1-4=Prompt (C,L,F,Overall), 5-11=Response (Acc,Coh,Rel,Obj,Cla,Con,Overall)
            try:
                rows.append({
                    "group": group,
                    "pair_number": pair_num,
                    "response_accuracy": float(cells[5].strip().replace(",", ".")),
                    "response_coherence": float(cells[6].strip().replace(",", ".")),
                    "response_relevance": float(cells[7].strip().replace(",", ".")),
                    "response_objectivity": float(cells[8].strip().replace(",", ".")),
                    "response_clarity": float(cells[9].strip().replace(",", ".")),
                    "response_conciseness": float(cells[10].strip().replace(",", ".")),
                })
                pair_num += 1
            except (ValueError, IndexError):
                pass
    
    return pd.DataFrame(rows)

def load_all_data() -> pd.DataFrame:
    """Load and merge prompt and response data."""
    prompt_df = load_prompt_data()
    response_df = extract_response_criteria_from_reports()
    
    # Merge on group and pair_number
    merged = prompt_df[["group", "pair_number", "prompt_clarity_structure", "prompt_linguistic_quality", "prompt_fairness"]].copy()
    if not response_df.empty:
        merged = merged.merge(response_df, on=["group", "pair_number"], how="left")
    
    return merged

def generate_heatmap_svg(criterion_name: str, column_name: str, df: pd.DataFrame) -> None:
    """Generate and save one SVG heatmap for a criterion."""
    # Check if column exists in dataframe
    if column_name not in df.columns:
        print(f"Warning: Column '{column_name}' not found in data")
        return
    
    # Pivot: groups on rows, pair_number on columns
    pivot = df.pivot_table(
        index="group",
        columns="pair_number",
        values=column_name,
        aggfunc="first"
    )
    
    # Sort groups consistently
    group_order = ["Gruppe1", "Gruppe2", "Gruppe3", "Gruppe4", "Gruppe5", "Gruppe6"]
    pivot = pivot.reindex([g for g in group_order if g in pivot.index])
    
    # Create figure
    fig, ax = plt.subplots(figsize=(24, 6))
    
    # Plot heatmap
    sns.heatmap(
        pivot,
        annot=True,
        fmt=".2f",
        cmap="RdYlGn",
        vmin=1.0,
        vmax=5.0,
        cbar_kws={"label": "Score (1-5)"},
        ax=ax,
        linewidths=0.5,
        linecolor="gray",
    )
    
    # Set font to Times New Roman
    plt.rcParams['font.family'] = 'Times New Roman'
    
    # Set title and labels
    ax.set_title(f"PEEM Criterion: {criterion_name}", fontsize=18, fontweight="bold", pad=15, fontfamily='Times New Roman')
    ax.set_xlabel("Prompt Number", fontsize=15, fontweight="bold", fontfamily='Times New Roman')
    ax.set_ylabel("Group", fontsize=15, fontweight="bold", fontfamily='Times New Roman')
    
    # Increase y-axis (group) label font size and set Times New Roman
    ax.set_yticklabels(ax.get_yticklabels(), fontsize=16, fontfamily='Times New Roman', fontweight='bold')
    ax.set_xticklabels(ax.get_xticklabels(), fontsize=14, fontfamily='Times New Roman')
    
    # Adjust layout for better spacing
    plt.tight_layout()
    
    # Save as SVG
    svg_path = OUTPUT_DIR / f"peem_heatmap_{criterion_name.lower().replace(' ', '_').replace('(', '').replace(')', '')}.svg"
    plt.savefig(svg_path, format="svg", bbox_inches="tight", dpi=100)
    print(f"Saved: {svg_path.name}")
    plt.close(fig)

def main():
    print("Loading data from CSV and reports...")
    df = load_all_data()
    print(f"Loaded {len(df)} records")
    
    print(f"\nGenerating {len(CRITERIA_COLUMNS)} heatmaps...")
    for criterion_name, column_name in CRITERIA_COLUMNS.items():
        generate_heatmap_svg(criterion_name, column_name, df)
    
    print("\nDone! SVG files saved to figures/ directory.")

if __name__ == "__main__":
    main()
