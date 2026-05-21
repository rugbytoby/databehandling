from __future__ import annotations

from pathlib import Path
import textwrap


OUT_DIR = Path("reports/peem_prompt_evaluation_reports/figures")
OUT_DIR.mkdir(parents=True, exist_ok=True)


def escape_xml(value: str) -> str:
    return (
        value.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
        .replace("'", "&apos;")
    )


def render_card(path: Path, title: str, blocks: list[tuple[str, str]]) -> None:
    width = 1500
    margin = 60
    line_height = 34
    wrapped_blocks: list[tuple[str, list[str]]] = []

    for label, text in blocks:
        lines: list[str] = []
        for para in text.split("\n"):
            if not para.strip():
                lines.append("")
            else:
                lines.extend(textwrap.wrap(para, width=85, break_long_words=False, break_on_hyphens=False))
        wrapped_blocks.append((label, lines))

    height = margin + 70
    for _, lines in wrapped_blocks:
        height += 52 + max(1, len(lines)) * line_height + 40
    height += margin

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        "<style>",
        "text { font-family: Arial, Helvetica, sans-serif; fill: #1f2937; }",
        ".title { font-size: 34px; font-weight: 700; }",
        ".label { font-size: 24px; font-weight: 700; fill: #2563eb; }",
        ".body { font-size: 22px; }",
        "</style>",
        '<rect x="0" y="0" width="100%" height="100%" fill="#f3f4f6" />',
    ]

    y = margin
    parts.append(f'<text class="title" x="{margin}" y="{y}">{escape_xml(title)}</text>')
    y += 70

    for label, lines in wrapped_blocks:
        box_top = y
        box_height = 52 + max(1, len(lines)) * line_height + 12
        parts.append(
            f'<rect x="{margin}" y="{box_top}" width="{width - margin * 2}" height="{box_height}" rx="18" fill="#ffffff" stroke="#d1d5db" stroke-width="2" />'
        )
        parts.append(f'<text class="label" x="{margin + 28}" y="{box_top + 32}">{escape_xml(label)}</text>')
        text_y = box_top + 76
        for line in lines:
            parts.append(f'<text class="body" x="{margin + 28}" y="{text_y}">{escape_xml(line)}</text>')
            text_y += line_height
        y = box_top + box_height + 30

    parts.append("</svg>")
    path.write_text("\n".join(parts), encoding="utf-8")


def main() -> None:
    render_card(
        OUT_DIR / "prompt_examples_gruppe2_v3.svg",
        "Prompt-eksempler: Gruppe 2",
        [
            (
                "Tidlig prompt (prompt 1)",
                '"Jeg vil gerne have dig til at færdiggøre hjemmesiden vis i de første 2 skærmbilleder med farverne fra det sidste skærmbillede. Der er et ikon for høretelefoner, det er til kategorien \'Lyd\'. Når man trykker på den, kommer man videre til siden som er vist i screenshot 2."',
            ),
            ("Sen prompt (prompt 12)", '"Det samme for Q3?"'),
        ],
    )

    render_card(
        OUT_DIR / "prompt_examples_gruppe6_v3.svg",
        "Prompt-eksempler: Gruppe 6",
        [
            (
                "Tidlig prompt (prompt 1)",
                '"Vi skal lave en fungerende digital løsning. Vi har til opgave at udvikle et kvalificeret visuelt bud på eller koncept på hvordan Aalborg universitets bookingside for udstyr (Aau medialab) kan gentænkes, så den blir mere intuitiv, effektiv og overskuelig for de studerende at gennemføre en booking. AAU Media Labs bestillingsside bruges dagligt af studerende der skal booke udstyr til medieproduktion. Platformen fungerer teknisk men opleves ofte som svær at navigere i, og visuelt fragmenteret, og ikke særlig intuitiv. mange brugere har svært ved hurtigt at finde det rigtige udstyr, skabe overblik over mulighederne, og gennemføre en booking uden unyttig friktion. Vi vedhæfter billeder af den nuværende hjemmeside fra Medialab, så du har en ide om hvordan det nuværende hjemmeside ser ud. derunder vedhæfter vi et billede fra Aalborg universitets hjemmeside, da vi gerne vil have at mediafab får samme røde tråd ift. farver, logo, fonter osv. som aalborg universitets hjemmeside. Derudover skal hjemmesiden have inspiration fra Netflix\' designpattern, ift. hvordan man finder de ting man gerne vil leje, og bliver inspirerede til nye ting. der er også vedhæftet billeder af Netflix startside. Billederne komme bagefter"',
            ),
            (
                "Sene prompts (prompt 16 og 18)",
                '"gør så man kan trykke på download briefing"\n\n"gør søgefunktionen mere intuitiv"',
            ),
        ],
    )


if __name__ == "__main__":
    main()
