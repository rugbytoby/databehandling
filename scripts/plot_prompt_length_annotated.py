import os
from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt


DATA_CSV = Path("reports/peem_prompt_evaluation_reports/figures/prompt_length/data/prompt_length_summary.csv")
TEXT_FILE = Path("kvantitativ undersøgelse.txt")
OUT_DIR = Path("reports/peem_prompt_evaluation_reports/figures/prompt_length/annotated")


def read_data():
    if not DATA_CSV.exists():
        raise FileNotFoundError(f"Data CSV not found: {DATA_CSV}")
    df = pd.read_csv(DATA_CSV)
    return df


def read_text():
    if not TEXT_FILE.exists():
        return ""
    return TEXT_FILE.read_text(encoding="utf-8")


def make_annotated_plot(df, text):
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    try:
        plt.style.use("seaborn-whitegrid")
    except Exception:
        plt.style.use("ggplot")
    fig, ax = plt.subplots(figsize=(11, 6))

    groups = sorted(df['group'].unique())
    cmap = plt.get_cmap('tab10')

    for i, g in enumerate(groups):
        sub = df[df['group'] == g]
        ax.plot(sub['prompt_number'], sub['prompt_chars'], marker='o', linestyle='-', label=g, color=cmap(i % 10))

    ax.set_xlabel('Promptnummer')
    ax.set_ylabel('Antal tegn (med mellemrum)')
    ax.set_title('Promptlængder per promptnummer — grupper vist individuelt')
    ax.legend(title='Gruppe', bbox_to_anchor=(1.02, 1), loc='upper left')

    # add text box on the right inside the figure
    textbox_ax = fig.add_axes([0.72, 0.12, 0.25, 0.6])
    textbox_ax.axis('off')
    wrapped = text.strip()
    if not wrapped:
        wrapped = 'Ingen tekstfil fundet: kvantitativ undersøgelse.txt'
    textbox_ax.text(0, 1, wrapped, va='top', ha='left', wrap=True)

    fig.tight_layout(rect=(0, 0, 0.7, 1))

    png_path = OUT_DIR / 'prompt_length_annotated.png'
    svg_path = OUT_DIR / 'prompt_length_annotated.svg'
    fig.savefig(png_path, dpi=200)
    fig.savefig(svg_path)
    plt.close(fig)
    return png_path, svg_path


def main():
    df = read_data()
    text = read_text()
    png, svg = make_annotated_plot(df, text)
    print(f"Wrote: {png}")
    print(f"Wrote: {svg}")


if __name__ == '__main__':
    main()
