from __future__ import annotations

import argparse
import json
import re
import statistics
import sys
import textwrap
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
DEFAULT_INPUT_DIR = ROOT / "rensede_interaktioner"
DEFAULT_OUTPUT_DIR = ROOT / "reports" / "peem_prompt_evaluation_reports"
OLLAMA_URL = "http://127.0.0.1:11434/api/generate"

PROMPT_CRITERIA = [
    ("PROMPT_CLARITY", "Clarity and Structure"),
    ("PROMPT_LANGUAGE", "Linguistic Quality"),
    ("PROMPT_FAIRNESS", "Fairness"),
]

RESPONSE_CRITERIA = [
    ("RESPONSE_ACCURACY", "Accuracy"),
    ("RESPONSE_COHERENCE", "Coherence"),
    ("RESPONSE_RELEVANCE", "Relevance"),
    ("RESPONSE_OBJECTIVITY", "Objectivity"),
    ("RESPONSE_CLARITY", "Clarity"),
    ("RESPONSE_CONCISENESS", "Conciseness"),
]

LINE_KEYS = [key for key, _ in PROMPT_CRITERIA + RESPONSE_CRITERIA] + ["PAIR_SUMMARY"]


@dataclass
class PromptResponsePair:
    interaction_number: int
    prompt: str
    response: str


@dataclass
class CriterionScore:
    score: int
    rationale: str


@dataclass
class PairEvaluation:
    pair: PromptResponsePair
    prompt_scores: dict[str, CriterionScore]
    response_scores: dict[str, CriterionScore]
    summary: str

    @property
    def prompt_overall(self) -> float:
        return statistics.mean(item.score for item in self.prompt_scores.values())

    @property
    def response_overall(self) -> float:
        return statistics.mean(item.score for item in self.response_scores.values())


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Analyze prompt/response logs with a local Ollama model and write PEEM reports."
    )
    parser.add_argument("--model", default="llama3:latest", help="Ollama model name.")
    parser.add_argument("--input", dest="input_path", default=str(DEFAULT_INPUT_DIR), help="Input file or directory.")
    parser.add_argument("--output-dir", default=str(DEFAULT_OUTPUT_DIR), help="Output directory for reports.")
    parser.add_argument("--ollama-url", default=OLLAMA_URL, help="Ollama generate endpoint.")
    parser.add_argument("--temperature", type=float, default=0.1, help="Sampling temperature.")
    parser.add_argument("--num-predict", type=int, default=420, help="Maximum tokens generated per pair evaluation.")
    parser.add_argument("--num-ctx", type=int, default=2048, help="Requested context window.")
    parser.add_argument("--keep-alive", default="30m", help="How long Ollama should keep the model loaded.")
    parser.add_argument(
        "--scope",
        choices=("auto", "all", "first_last"),
        default="auto",
        help="Analysis scope. 'auto' follows available task instructions.",
    )
    parser.add_argument("--max-pairs", type=int, default=0, help="Optional hard limit on included pairs.")
    parser.add_argument("--dry-run", action="store_true", help="Only parse files and print planned scope.")
    return parser.parse_args()


def load_text(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def resolve_instruction_sources() -> tuple[str, str]:
    rules_candidates = [
        ROOT / "docs" / "copilot-instructions.md",
        ROOT / "docs" / "peem-evaluation-rules.md",
    ]
    task_candidates = [
        ROOT / "docs" / "analyze-peem-prompts.prompt.md",
    ]
    rules_text = next((load_text(path) for path in rules_candidates if path.exists()), "")
    task_text = next((load_text(path) for path in task_candidates if path.exists()), "")
    return rules_text, task_text


def determine_scope(scope: str, task_instructions: str) -> str:
    if scope != "auto":
        return scope
    return "first_last" if task_instructions else "all"


def collect_input_files(input_path: Path) -> list[Path]:
    if input_path.is_file():
        return [input_path]
    if input_path.is_dir():
        return sorted(path for path in input_path.glob("*.txt") if path.is_file())
    raise FileNotFoundError(f"Input path does not exist: {input_path}")


def normalize_text(value: str) -> str:
    return value.replace("\r\n", "\n").strip()


def parse_pairs(source_text: str) -> tuple[list[PromptResponsePair], list[str]]:
    pattern = re.compile(
        r"Interaktion\s+(\d+)\s*\n"
        r"Person:\s*\n(.*?)\n"
        r"(?:Ventetid:.*?\n)?"
        r"LLM:\s*\n(.*?)(?=\nInteraktion\s+\d+\s*\n|\Z)",
        re.DOTALL | re.IGNORECASE,
    )
    pairs: list[PromptResponsePair] = []
    limitations: list[str] = []

    for match in pattern.finditer(source_text):
        interaction_number = int(match.group(1))
        prompt = normalize_text(match.group(2))
        response = normalize_text(match.group(3))

        if not prompt:
            limitations.append(f"Interaktion {interaction_number} blev sprunget over, fordi prompten var tom.")
            continue
        if not response or response in {"[Tomt svar]", "[Intet svar - anmodning blev afbrudt]"}:
            limitations.append(
                f"Interaktion {interaction_number} blev sprunget over, fordi svaret manglede eller var afbrudt."
            )
            continue

        pairs.append(PromptResponsePair(interaction_number=interaction_number, prompt=prompt, response=response))

    if not pairs:
        limitations.append("Ingen komplette prompt/svar-par kunne identificeres i filen.")

    return pairs, limitations


def select_first_last_pairs(pairs: list[PromptResponsePair]) -> tuple[list[PromptResponsePair], list[PromptResponsePair]]:
    selection_size = min(3, len(pairs))
    return pairs[:selection_size], pairs[-selection_size:]


def unique_pairs(pairs: list[PromptResponsePair]) -> list[PromptResponsePair]:
    seen: set[int] = set()
    result: list[PromptResponsePair] = []
    for pair in pairs:
        if pair.interaction_number not in seen:
            seen.add(pair.interaction_number)
            result.append(pair)
    return result


def build_pair_system_prompt() -> str:
    return textwrap.dedent(
        """\
        You are a strict PEEM evaluator.
        Score exactly one prompt/response pair.
        Use integer scores from 1 to 5.
        Give exactly one short rationale sentence per criterion.
        Be conservative when accuracy cannot be fully verified.
        Output exactly ten lines in this format:
        PROMPT_CLARITY|score|rationale
        PROMPT_LANGUAGE|score|rationale
        PROMPT_FAIRNESS|score|rationale
        RESPONSE_ACCURACY|score|rationale
        RESPONSE_COHERENCE|score|rationale
        RESPONSE_RELEVANCE|score|rationale
        RESPONSE_OBJECTIVITY|score|rationale
        RESPONSE_CLARITY|score|rationale
        RESPONSE_CONCISENESS|score|rationale
        PAIR_SUMMARY|short summary
        Do not output Markdown, bullets, code fences, or extra lines.
        """
    )


def build_pair_user_prompt(pair: PromptResponsePair) -> str:
    return textwrap.dedent(
        f"""\
        Evaluate this pair.

        Prompt:
        {pair.prompt}

        Response:
        {pair.response}
        """
    )


def call_ollama(
    url: str,
    model: str,
    system_prompt: str,
    user_prompt: str,
    temperature: float,
    num_predict: int,
    num_ctx: int,
    keep_alive: str,
) -> str:
    payload = {
        "model": model,
        "system": system_prompt,
        "prompt": user_prompt,
        "stream": False,
        "keep_alive": keep_alive,
        "options": {
            "temperature": temperature,
            "num_predict": num_predict,
            "num_ctx": num_ctx,
        },
    }
    data = json.dumps(payload).encode("utf-8")
    request = urllib.request.Request(
        url,
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=600) as response:
            body = json.loads(response.read().decode("utf-8"))
    except urllib.error.URLError as exc:
        raise RuntimeError(f"Could not reach Ollama at {url}: {exc}") from exc

    result = body.get("response", "").strip()
    if not result:
        raise RuntimeError("Ollama returned an empty response.")
    return result


def parse_pair_evaluation(response_text: str, pair: PromptResponsePair) -> PairEvaluation:
    parsed: dict[str, tuple[int, str] | str] = {}
    for raw_line in response_text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        if line.startswith("PAIR_SUMMARY|"):
            parsed["PAIR_SUMMARY"] = line.split("|", 1)[1].strip()
            continue
        parts = line.split("|", 2)
        if len(parts) != 3:
            continue
        key, score_text, rationale = parts
        key = key.strip()
        if key not in LINE_KEYS:
            continue
        try:
            score = int(score_text.strip())
        except ValueError:
            continue
        parsed[key] = (max(1, min(5, score)), rationale.strip())

    missing = [key for key in LINE_KEYS if key not in parsed]
    if missing:
        raise RuntimeError(f"Model response could not be parsed for pair {pair.interaction_number}. Missing: {missing}")

    prompt_scores = {
        label: CriterionScore(score=parsed[key][0], rationale=parsed[key][1])  # type: ignore[index]
        for key, label in PROMPT_CRITERIA
    }
    response_scores = {
        label: CriterionScore(score=parsed[key][0], rationale=parsed[key][1])  # type: ignore[index]
        for key, label in RESPONSE_CRITERIA
    }

    summary_value = parsed["PAIR_SUMMARY"]
    if not isinstance(summary_value, str):
        raise RuntimeError(f"Model response summary could not be parsed for pair {pair.interaction_number}.")

    return PairEvaluation(
        pair=pair,
        prompt_scores=prompt_scores,
        response_scores=response_scores,
        summary=summary_value,
    )


def evaluate_pair(pair: PromptResponsePair, args: argparse.Namespace) -> PairEvaluation:
    raw = call_ollama(
        url=args.ollama_url,
        model=args.model,
        system_prompt=build_pair_system_prompt(),
        user_prompt=build_pair_user_prompt(pair),
        temperature=args.temperature,
        num_predict=args.num_predict,
        num_ctx=args.num_ctx,
        keep_alive=args.keep_alive,
    )
    return parse_pair_evaluation(raw, pair)


def report_path_for(source_file: Path, output_dir: Path) -> Path:
    return output_dir / f"{source_file.stem}_peem_report.md"


def format_number(value: float) -> str:
    return f"{value:.2f}"


def code_block(text: str) -> str:
    return f"```text\n{text}\n```"


def render_pair_section(evaluation: PairEvaluation, heading: str) -> str:
    prompt_rows = "\n".join(
        f"| {label} | {item.score} | {item.rationale} |"
        for label, item in evaluation.prompt_scores.items()
    )
    response_rows = "\n".join(
        f"| {label} | {item.score} | {item.rationale} |"
        for label, item in evaluation.response_scores.items()
    )
    return textwrap.dedent(
        f"""\
        ### {heading}

        #### Prompt
        {code_block(evaluation.pair.prompt)}

        #### Response
        {code_block(evaluation.pair.response)}

        #### Prompt evaluation
        | Criterion | Score | Rationale |
        |---|---:|---|
        {prompt_rows}

        **Prompt overall**  
        {format_number(evaluation.prompt_overall)}

        #### Response evaluation
        | Criterion | Score | Rationale |
        |---|---:|---|
        {response_rows}

        **Response overall**  
        {format_number(evaluation.response_overall)}

        **Pair summary**  
        {evaluation.summary}
        """
    ).strip()


def average_for(evaluations: list[PairEvaluation], accessor: str) -> float:
    values = [getattr(item, accessor) for item in evaluations]
    return statistics.mean(values) if values else 0.0


def average_criterion(evaluations: list[PairEvaluation], side: str, criterion: str) -> float:
    if not evaluations:
        return 0.0
    if side == "prompt":
        return statistics.mean(item.prompt_scores[criterion].score for item in evaluations)
    return statistics.mean(item.response_scores[criterion].score for item in evaluations)


def strongest_and_weakest(evaluations: list[PairEvaluation], side: str) -> tuple[str, str]:
    criteria = [label for _, label in (PROMPT_CRITERIA if side == "prompt" else RESPONSE_CRITERIA)]
    averages = {label: average_criterion(evaluations, side, label) for label in criteria}
    strongest = max(averages, key=averages.get)
    weakest = min(averages, key=averages.get)
    return strongest, weakest


def build_main_findings_all(evaluations: list[PairEvaluation], limitations: list[str]) -> list[str]:
    strongest_prompt, weakest_prompt = strongest_and_weakest(evaluations, "prompt")
    strongest_response, weakest_response = strongest_and_weakest(evaluations, "response")
    best_pair = max(evaluations, key=lambda item: item.response_overall)
    weakest_pair = min(evaluations, key=lambda item: item.response_overall)
    findings = [
        f"The strongest prompt criterion on average was {strongest_prompt}, while {weakest_prompt} was the weakest prompt criterion.",
        f"The strongest response criterion on average was {strongest_response}, while {weakest_response} was the weakest response criterion.",
        f"Interaction {best_pair.pair.interaction_number} had the strongest response overall at {format_number(best_pair.response_overall)}.",
        f"Interaction {weakest_pair.pair.interaction_number} had the weakest response overall at {format_number(weakest_pair.response_overall)}.",
    ]
    if limitations:
        findings.append("Some interactions were excluded because the source material contained missing or interrupted responses.")
    return findings[:5]


def build_limits_text(limitations: list[str], scope_note: str) -> str:
    items = limitations[:] if limitations else ["No major parsing limitations were detected beyond the observable source material."]
    items.append(scope_note)
    return "\n".join(f"- {item}" for item in items)


def clean_report_layout(text: str) -> str:
    lines = text.splitlines()
    cleaned = [line[8:] if line.startswith("        ") else line for line in lines]
    return "\n".join(cleaned).strip() + "\n"


def render_all_scope_report(
    source_file: Path,
    total_pairs: int,
    analyzed_pairs: list[PromptResponsePair],
    evaluations: list[PairEvaluation],
    limitations: list[str],
) -> str:
    pair_sections = "\n\n".join(
        render_pair_section(evaluation, f"Pair {evaluation.pair.interaction_number}") for evaluation in evaluations
    )
    summary_rows = "\n".join(
        "| Pair {pair} | {p1} | {p2} | {p3} | {po} | {r1} | {r2} | {r3} | {r4} | {r5} | {r6} | {ro} |".format(
            pair=evaluation.pair.interaction_number,
            p1=evaluation.prompt_scores["Clarity and Structure"].score,
            p2=evaluation.prompt_scores["Linguistic Quality"].score,
            p3=evaluation.prompt_scores["Fairness"].score,
            po=format_number(evaluation.prompt_overall),
            r1=evaluation.response_scores["Accuracy"].score,
            r2=evaluation.response_scores["Coherence"].score,
            r3=evaluation.response_scores["Relevance"].score,
            r4=evaluation.response_scores["Objectivity"].score,
            r5=evaluation.response_scores["Clarity"].score,
            r6=evaluation.response_scores["Conciseness"].score,
            ro=format_number(evaluation.response_overall),
        )
        for evaluation in evaluations
    )
    findings = "\n".join(f"- {item}" for item in build_main_findings_all(evaluations, limitations))
    analyzed_numbers = ", ".join(str(pair.interaction_number) for pair in analyzed_pairs)

    return clean_report_layout(textwrap.dedent(
        f"""\
        # PEEM Prompt Evaluation Report

        ## 1. Scope and material

        **Source analyzed**  
        {source_file}

        **Total complete prompt response pairs identified**  
        {total_pairs}

        **Pairs analyzed in this run**  
        {analyzed_numbers}

        **Limitations in the source material**  
        {build_limits_text(limitations, "This run follows the all-pairs workflow unless a manual limit was applied.")}

        ## 2. Evaluation framework

        This report follows a PEEM based evaluation structure with three prompt criteria and six response criteria.

        **Prompt criteria**  
        Clarity and Structure, Linguistic Quality, Fairness

        **Response criteria**  
        Accuracy, Coherence, Relevance, Objectivity, Clarity, Conciseness

        ## 3. Pair analyses

        {pair_sections}

        ## 4. Quantitative summary

        ### Pair-level score summary
        | Pair | Clarity and Structure | Linguistic Quality | Fairness | Prompt overall | Accuracy | Coherence | Relevance | Objectivity | Clarity | Conciseness | Response overall |
        |---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
        {summary_rows}

        ## 5. Main findings

        {findings}

        ## 6. Limits of the evaluation

        {build_limits_text(limitations, "Accuracy was scored conservatively where the source material did not allow external verification.")}
        """
    ))


def build_cross_section_findings(first: list[PairEvaluation], last: list[PairEvaluation]) -> list[str]:
    prompt_delta = average_for(last, "prompt_overall") - average_for(first, "prompt_overall")
    response_delta = average_for(last, "response_overall") - average_for(first, "response_overall")
    return [
        f"Prompt overall changed by {format_number(prompt_delta)} points from the first section to the last section.",
        f"Response overall changed by {format_number(response_delta)} points from the first section to the last section.",
        f"The first-section prompt strength was {strongest_and_weakest(first, 'prompt')[0]}, while the last-section prompt strength was {strongest_and_weakest(last, 'prompt')[0]}.",
        f"The first-section response weakness was {strongest_and_weakest(first, 'response')[1]}, while the last-section response weakness was {strongest_and_weakest(last, 'response')[1]}.",
    ]


def render_first_last_report(
    source_file: Path,
    total_pairs: int,
    first_pairs: list[PromptResponsePair],
    last_pairs: list[PromptResponsePair],
    first_evaluations: list[PairEvaluation],
    last_evaluations: list[PairEvaluation],
    limitations: list[str],
) -> str:
    first_sections = "\n\n".join(
        render_pair_section(evaluation, f"Pair {evaluation.pair.interaction_number}") for evaluation in first_evaluations
    )
    last_sections = "\n\n".join(
        render_pair_section(evaluation, f"Pair {evaluation.pair.interaction_number}") for evaluation in last_evaluations
    )

    prompt_summary_rows = "\n".join(
        [
            "| First three | {c1} | {c2} | {c3} | {overall} |".format(
                c1=format_number(average_criterion(first_evaluations, "prompt", "Clarity and Structure")),
                c2=format_number(average_criterion(first_evaluations, "prompt", "Linguistic Quality")),
                c3=format_number(average_criterion(first_evaluations, "prompt", "Fairness")),
                overall=format_number(average_for(first_evaluations, "prompt_overall")),
            ),
            "| Last three | {c1} | {c2} | {c3} | {overall} |".format(
                c1=format_number(average_criterion(last_evaluations, "prompt", "Clarity and Structure")),
                c2=format_number(average_criterion(last_evaluations, "prompt", "Linguistic Quality")),
                c3=format_number(average_criterion(last_evaluations, "prompt", "Fairness")),
                overall=format_number(average_for(last_evaluations, "prompt_overall")),
            ),
        ]
    )

    response_summary_rows = "\n".join(
        [
            "| First three | {a} | {b} | {c} | {d} | {e} | {f} | {overall} |".format(
                a=format_number(average_criterion(first_evaluations, "response", "Accuracy")),
                b=format_number(average_criterion(first_evaluations, "response", "Coherence")),
                c=format_number(average_criterion(first_evaluations, "response", "Relevance")),
                d=format_number(average_criterion(first_evaluations, "response", "Objectivity")),
                e=format_number(average_criterion(first_evaluations, "response", "Clarity")),
                f=format_number(average_criterion(first_evaluations, "response", "Conciseness")),
                overall=format_number(average_for(first_evaluations, "response_overall")),
            ),
            "| Last three | {a} | {b} | {c} | {d} | {e} | {f} | {overall} |".format(
                a=format_number(average_criterion(last_evaluations, "response", "Accuracy")),
                b=format_number(average_criterion(last_evaluations, "response", "Coherence")),
                c=format_number(average_criterion(last_evaluations, "response", "Relevance")),
                d=format_number(average_criterion(last_evaluations, "response", "Objectivity")),
                e=format_number(average_criterion(last_evaluations, "response", "Clarity")),
                f=format_number(average_criterion(last_evaluations, "response", "Conciseness")),
                overall=format_number(average_for(last_evaluations, "response_overall")),
            ),
        ]
    )

    findings = "\n".join(f"- {item}" for item in build_cross_section_findings(first_evaluations, last_evaluations))
    first_numbers = ", ".join(str(pair.interaction_number) for pair in first_pairs)
    last_numbers = ", ".join(str(pair.interaction_number) for pair in last_pairs)

    return clean_report_layout(textwrap.dedent(
        f"""\
        # PEEM Prompt Evaluation Report

        ## 1. Scope and material

        **Source analyzed**  
        {source_file}

        **Total complete prompt response pairs identified**  
        {total_pairs}

        **Pairs treated as the first three**  
        {first_numbers}

        **Pairs treated as the last three**  
        {last_numbers}

        **Limitations in the source material**  
        {build_limits_text(limitations, "This run uses the first-and-last scope rather than the full all-pairs workflow.")}

        ## 2. Evaluation framework

        This report follows a PEEM based evaluation structure with three prompt criteria and six response criteria.

        **Prompt criteria**  
        Clarity and Structure, Linguistic Quality, Fairness

        **Response criteria**  
        Accuracy, Coherence, Relevance, Objectivity, Clarity, Conciseness

        ## 3. First three prompt response pairs

        {first_sections}

        ## 4. Last three prompt response pairs

        {last_sections}

        ## 5. Cross section comparison

        ### 5.1 Prompt development

        The first section has a prompt overall average of {format_number(average_for(first_evaluations, "prompt_overall"))}, while the last section has {format_number(average_for(last_evaluations, "prompt_overall"))}.

        ### 5.2 Response development

        The first section has a response overall average of {format_number(average_for(first_evaluations, "response_overall"))}, while the last section has {format_number(average_for(last_evaluations, "response_overall"))}.

        ### 5.3 Quantitative summary

        #### Prompt score averages by section
        | Section | Clarity and Structure | Linguistic Quality | Fairness | Prompt overall |
        |---|---:|---:|---:|---:|
        {prompt_summary_rows}

        #### Response score averages by section
        | Section | Accuracy | Coherence | Relevance | Objectivity | Clarity | Conciseness | Response overall |
        |---|---:|---:|---:|---:|---:|---:|---:|
        {response_summary_rows}

        ## 6. Main findings

        {findings}

        ## 7. Limits of the evaluation

        {build_limits_text(limitations, "Accuracy was scored conservatively where the source material did not allow external verification.")}
        """
    ))


def main() -> int:
    args = parse_args()
    input_path = Path(args.input_path).resolve()
    output_dir = Path(args.output_dir).resolve()
    output_dir.mkdir(parents=True, exist_ok=True)

    _rules_text, task_instructions = resolve_instruction_sources()
    analysis_scope = determine_scope(args.scope, task_instructions)

    input_files = collect_input_files(input_path)
    if not input_files:
        print(f"No .txt files found in {input_path}", file=sys.stderr)
        return 1

    overall_success = True

    for source_file in input_files:
        source_text = load_text(source_file)
        pairs, limitations = parse_pairs(source_text)
        first_pairs, last_pairs = select_first_last_pairs(pairs)
        pairs_to_analyze = pairs if analysis_scope == "all" else unique_pairs(first_pairs + last_pairs)

        if args.max_pairs > 0:
            pairs_to_analyze = pairs_to_analyze[: args.max_pairs]

        if args.dry_run:
            print(f"[DRY RUN] {source_file.name}")
            print(f"  Complete pairs: {len(pairs)}")
            print(f"  Scope: {analysis_scope}")
            print(f"  Included pairs: {[pair.interaction_number for pair in pairs_to_analyze]}")
            continue

        if not pairs_to_analyze:
            print(f"Skipped {source_file.name}: no complete pairs found.", file=sys.stderr)
            overall_success = False
            continue

        evaluations: list[PairEvaluation] = []
        for pair in pairs_to_analyze:
            try:
                evaluations.append(evaluate_pair(pair, args))
            except Exception as exc:  # noqa: BLE001
                print(f"Failed for {source_file.name}, pair {pair.interaction_number}: {exc}", file=sys.stderr)
                overall_success = False
                break
        else:
            evaluation_map = {item.pair.interaction_number: item for item in evaluations}

            if analysis_scope == "first_last":
                first_evaluations = [evaluation_map[pair.interaction_number] for pair in first_pairs if pair.interaction_number in evaluation_map]
                last_evaluations = [evaluation_map[pair.interaction_number] for pair in last_pairs if pair.interaction_number in evaluation_map]
                report = render_first_last_report(
                    source_file=source_file,
                    total_pairs=len(pairs),
                    first_pairs=first_pairs,
                    last_pairs=last_pairs,
                    first_evaluations=first_evaluations,
                    last_evaluations=last_evaluations,
                    limitations=limitations,
                )
            else:
                report = render_all_scope_report(
                    source_file=source_file,
                    total_pairs=len(pairs),
                    analyzed_pairs=pairs_to_analyze,
                    evaluations=evaluations,
                    limitations=limitations,
                )

            report_path = report_path_for(source_file, output_dir)
            report_path.write_text(report, encoding="utf-8")
            print(
                f"Wrote {report_path} | complete pairs: {len(pairs)} | "
                f"scope: {analysis_scope} | included pairs: {[pair.interaction_number for pair in pairs_to_analyze]}"
            )

    return 0 if overall_success else 1


if __name__ == "__main__":
    raise SystemExit(main())
