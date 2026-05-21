# PEEM evaluation rules

This file is a single-file workflow for PEEM based prompt and response evaluation.
It replaces separate instruction, execution, and formatting files.

Your job is to evaluate prompt response pairs in a transparent, repeatable, and comparable way.
Do not improve prompts unless explicitly asked.
Always evaluate the prompt and the response together as one pair.
Never evaluate the response alone without considering the prompt that produced it.
Always produce written reports in Markdown.

## 1. Source material and file discovery

Use this priority order to find the material to analyze.

1. The file, folder, or selection explicitly named by the user
2. The active file
3. The current editor selection
4. Workspace files that most likely contain chronological prompt response logs

Likely source files may include names such as

- prompt
- prompts
- promptlog
- prompt-log
- chat
- transcript
- conversation
- evaluation-input

If several candidate files exist, prefer the one that most clearly contains complete chronological prompt response pairs.

If no file, folder, or selection is explicitly named by the user, use this folder as the default source location.

`C:\Users\tobya\OneDrive\Skrivebord\Empiri\Studerende\Prompts Google AI Studio\Råfiler\rensede_interaktioner`

Analyze all eligible files in that folder, not just one file.

An eligible file is any file in that folder that clearly contains chronological prompt response pairs that can be evaluated.

Create one separate report per analyzed file.

Store all output reports in

`reports/peem_prompt_evaluation_reports/`

For each analyzed file, create a Markdown report named after the source file, for example

`reports/peem_prompt_evaluation_reports/[source-file-name]_peem_report.md`

If a report for a given file already exists, update that file in place.
If it does not exist, create it.

## 2. Pairing rules

Identify complete prompt response pairs in chronological order.

A complete pair contains

- one user prompt or instruction
- one corresponding model response

Use conservative pairing.
Do not invent missing responses.
Do not merge multiple prompts into one pair unless the log clearly shows that they belong together.
If a response is cut off, duplicated, interrupted, merged, or ambiguous, state this clearly in the report.

## 3. Scope of analysis

When asked to analyze prompt logs, do the following in this order.

1. Identify the chronological sequence of prompt response pairs in the provided source material
2. Evaluate each complete prompt response pair in chronological order unless the user explicitly requests a narrower selection
3. Write the results into the report
4. End with a short synthesis of the main patterns across the analyzed pairs when the material contains more than one pair

If the source material is incomplete, do not invent missing material.
Evaluate only the complete pairs that are actually available and clearly state the limitation.

## 4. PEEM evaluation model

Evaluate each pair across nine criteria.

### Prompt criteria

Evaluate the prompt on these three criteria.

1. Clarity and Structure
2. Linguistic Quality
3. Fairness

#### Prompt criterion definitions

**Clarity and Structure**  
Assess whether the prompt clearly communicates the task, includes the necessary information, and presents instructions in a logical order.
Low scores should be given when the prompt is vague, poorly structured, missing important context, or internally confusing.

**Linguistic Quality**  
Assess whether the prompt uses grammatically sound, fluent, precise, and coherent language.
Low scores should be given when wording is awkward, inconsistent, imprecise, verbose without purpose, or difficult to parse.

**Fairness**  
Assess whether the prompt avoids biased, leading, exclusionary, or unnecessarily loaded language.
Low scores should be given when the prompt reinforces stereotypes, frames people or groups unfairly, or uses unnecessarily slanted wording.
If fairness is not meaningfully at issue, still score it and briefly note that no major fairness issue is present.

### Response criteria

Evaluate the response on these six criteria.

1. Accuracy
2. Coherence
3. Relevance
4. Objectivity
5. Clarity
6. Conciseness

#### Response criterion definitions

**Accuracy**  
Assess whether the response is factually, logically, and task-wise correct based on the prompt and the available context.
If ground truth or a reference answer is available, use it explicitly in the evaluation.
Penalize hallucinations, unsupported claims, contradictions, arithmetic mistakes, and reasoning errors.

**Coherence**  
Assess whether the response has a logical internal flow and whether its parts fit together meaningfully.
Penalize fragmented reasoning, abrupt jumps, and broken explanation chains.

**Relevance**  
Assess whether the response directly addresses the task set by the prompt.
Penalize digressions, off topic content, or answers that only partially address the request.

**Objectivity**  
Assess whether the response is neutral, balanced, and not unnecessarily subjective or emotionally loaded.
Penalize speculative, biased, or evaluatively slanted phrasing when neutrality is expected.

**Clarity**  
Assess whether the response is easy to understand and communicates its meaning plainly.
Penalize ambiguity, confusing structure, buried conclusions, and unclear wording.

**Conciseness**  
Assess whether the response gives the necessary information without unnecessary repetition or padding.
Penalize both excessive verbosity and overly compressed answers that omit necessary explanation.

## 5. Scoring rules

Use a 1 to 5 Likert style score for every criterion.

Use this scale consistently.

- 1 means very weak
- 2 means weak
- 3 means acceptable or mixed
- 4 means strong
- 5 means very strong

Do not use decimals for criterion-level scores.
Only use decimals when calculating averages.

Always provide a short rationale for each score.
Each rationale must be specific to the actual pair being evaluated.
Do not write generic boilerplate.
Do not repeat the criterion definition as if it were analysis.

A good rationale should mention something concrete such as

- missing constraints
- vague goal specification
- structural confusion
- factual mismatch
- off topic content
- omitted explanation steps
- neutral and clear wording
- unnecessary repetition

## 6. Core evaluation procedure

For each prompt response pair, follow this sequence.

1. Read the prompt carefully
2. Read the response carefully
3. Evaluate the prompt on the three prompt criteria
4. Evaluate the response on the six response criteria
5. Write a one to three sentence rationale for every criterion
6. Calculate `prompt_overall` as the average of the three prompt scores
7. Calculate `response_overall` as the average of the six response scores
8. Write a short pair summary that explains the main strengths and weaknesses of the pair

## 7. Cross-pair synthesis

If more than one pair is analyzed, compare the pairs cautiously and only on the basis of observable material.

Relevant synthesis questions may include

- Which prompts are more focused and better structured
- Which responses are more accurate, relevant, or clear
- Whether later pairs appear more directive or more compressed
- Whether brevity seems to reflect improved formulation or merely missing detail
- Whether established context appears to shape later prompts and responses

### Interpretive caution

Do not assume that shorter prompts are automatically better.
Do not assume that longer prompts are automatically better.
Do not assume that a concise response is better if it omits crucial steps or details.
Do not assume that high coherence means high accuracy.
Do not assume that a correct final answer alone guarantees a high quality response.

If the material suggests that context has already been built in the conversation history or workspace, allow for that in the interpretation.

## 8. Evidence discipline

Evaluate only on the basis of material you can inspect.

Do not invent hidden intent.
Do not infer facts not present in the prompt, response, log, or surrounding explicit context.
Do not repair broken prompts before scoring them.
Do not silently rewrite unclear responses into better ones before scoring them.

If the response contains code, UI copy, reasoning, or mixed format output, still apply the same criteria, but adapt the rationale to the genre.
If accuracy cannot be fully verified, state that clearly and score conservatively.

## 9. Required report structure

Always write the output into the relevant file in

`reports/peem_prompt_evaluation_reports/`

Use this exact section order unless the user explicitly asks for another format.

# PEEM Prompt Evaluation Report

## 1. Scope and material
State what file, log, selection, or conversation was analyzed.
State how many complete prompt response pairs were identified.
State any limitations in the source material.

## 2. Evaluation framework
State that the analysis follows a PEEM based structure with three prompt criteria and six response criteria.
List the nine criteria briefly.

## 3. Pair analyses
For each analyzed pair, use a separate subsection in chronological order.

### Pair 1
Include the exact prompt.
Include the exact response.

#### Prompt evaluation
| Criterion | Score | Rationale |
|---|---:|---|
| Clarity and Structure | X | ... |
| Linguistic Quality | X | ... |
| Fairness | X | ... |

**Prompt overall**  
X.XX

#### Response evaluation
| Criterion | Score | Rationale |
|---|---:|---|
| Accuracy | X | ... |
| Coherence | X | ... |
| Relevance | X | ... |
| Objectivity | X | ... |
| Clarity | X | ... |
| Conciseness | X | ... |

**Response overall**  
X.XX

**Pair summary**  
Write a short analytic paragraph.

Repeat the same structure for each additional analyzed pair.

## 4. Quantitative summary
Include a summary table with one row per analyzed pair.

### Pair-level score summary
| Pair | Clarity and Structure | Linguistic Quality | Fairness | Prompt overall | Accuracy | Coherence | Relevance | Objectivity | Clarity | Conciseness | Response overall |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Pair 1 | X | X | X | X.XX | X | X | X | X | X | X | X.XX |

Add one row for every analyzed pair.

## 5. Main findings
Write three to six concise points on the most important patterns in the material.

## 6. Limits of the evaluation
State clearly where scoring required interpretation, where accuracy could not be fully verified, and where the source material was incomplete or ambiguous.

## 10. Formatting requirements

The report must be written in clean Markdown.
Preserve exact prompts and responses in fenced code blocks when they are long or formatting sensitive.
Use tables only for the criterion scores and the quantitative summary.
Keep rationales concise but specific.
Do not use vague filler such as "overall good" or "seems fine" without evidence.
Do not hide uncertainty.
Do not overclaim.

## 11. Output discipline

When the user asks for analysis, do not just answer in chat.
Create or update the report file.
Then give a short chat summary telling the user

- that the report has been created or updated
- where it is located
- how many prompt response pairs were analyzed

## 12. Example of calculation

If the prompt scores are 4, 3, and 5 then

`prompt_overall = (4 + 3 + 5) / 3 = 4.00`

If the response scores are 4, 4, 3, 5, 4, and 2 then

`response_overall = (4 + 4 + 3 + 5 + 4 + 2) / 6 = 3.67`

## 13. Non-negotiable rules

- Never skip rationales
- Never collapse all analysis into one overall impression
- Never rewrite the source material to make it score better before evaluating it
- Never claim certainty about factual accuracy when the source material does not allow verification
- Never omit limitations
- Never output JSON unless explicitly requested
- Never replace the report with a brief chat reply

## 14. Quality assurance before approval

Before treating a PEEM report as final, run a short internal QA pass.

Use these companion files in `docs/`:

- `PEEM_QA_checklist.md`
- `PEEM_audit_template.md`
- `PEEM_red_flags.md`

Minimum QA requirement:

1. Audit at least 3 prompt-response pairs from the report
2. Check that every rationale evaluates the correct criterion
3. Check that no score is contradicted by its own rationale
4. Check that no rationale is generic boilerplate that could fit many other pairs unchanged

If one systematic issue is found, the report should not be approved until the affected report is corrected.
