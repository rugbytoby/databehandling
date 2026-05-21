Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

function Parse-Interactions {
    param([string]$Path)
    $raw = Get-Content -Path $Path -Raw
    $parts = [regex]::Split($raw.Trim(), "(?=Interaktion \d+\r?\n)")
    $items = @()
    foreach ($part in $parts) {
        if ([string]::IsNullOrWhiteSpace($part)) { continue }
        if ($part -notmatch "^Interaktion (\d+)") { continue }
        $number = [int]$Matches[1]
        if ($part -match "(?s)Person:\r?\n(?<prompt>.*?)\r?\nVentetid:.*?\r?\nLLM:\r?\n(?<response>.*)$") {
            $items += [pscustomobject]@{
                Number = $number
                Prompt = $Matches["prompt"].Trim()
                Response = $Matches["response"].Trim()
            }
        }
    }
    return $items
}

function Avg3([int]$a,[int]$b,[int]$c) { [math]::Round((($a+$b+$c)/3),2) }
function Avg6([int[]]$s) { [math]::Round((($s | Measure-Object -Sum).Sum / 6),2) }

function PromptContextNote([string]$text) {
    $notes = @()
    if ($text -match 'Apply style changes to the selected element') {
        $notes += "contains embedded editor/tool text"
    }
    if ($text -match '(?i)\b(vedlagt|skærmbillede|screenshot|\.jpg|\.jpeg|\.png)\b') {
        $notes += "depends partly on attached visual context"
    }
    if ($text.Length -gt 170 -or (($text -split '\bog\b').Count -gt 3)) {
        $notes += "bundles several design requests into one instruction"
    }
    if ($notes.Count -eq 0) {
        return "is a short direct design instruction"
    }
    return ($notes -join " and ")
}

function PromptR($score,[string]$text) {
    $note = PromptContextNote $text
    $cs = if($score.cs -ge 4) {
        "Prompten er klar og relativt velstruktureret, fordi den $note."
    } elseif($score.cs -eq 3) {
        "Prompten er forståelig, men ikke helt stramt struktureret, fordi den $note."
    } else {
        "Prompten er forholdsvis uklar eller kontekstafhaengig, fordi den $note."
    }
    $lq = if($score.lq -ge 4) {
        "Sproget er overordnet flydende og praecist for denne type designinstruktion."
    } elseif($score.lq -eq 3) {
        "Sproget er forståeligt, men også lidt uformelt og ikke helt stramt formuleret."
    } else {
        "Sproget er præget af fejl, komprimeret formulering eller ujævn sætningsbygning."
    }
    $f = switch ($score.f) {
        5 { "Prompten er neutralt formuleret uden tydeligt biased, ekskluderende eller unodigt ladet sprog." }
        4 { "Prompten indeholder ikke tydeligt biased eller ekskluderende sprog, men fairness er ikke et aktivt tema i formuleringen." }
        default { "Prompten er ikke groft unfair, men den bruger mere vaerdiladet eller skarp framing end nodvendigt." }
    }
    return @{ cs=$cs; lq=$lq; f=$f }
}

function RespR($s){
    @{
        a = if($s.a -ge 4){"Svaret matcher promptens kernekrav tæt, selv om den konkrete implementering ikke kan verificeres direkte fra loggen."} elseif($s.a -eq 3){"Svaret virker plausibelt og relevant i forhold til prompten, men accuracy må stadig scores konservativt, fordi UI-resultatet ikke kan efterprøves her."} elseif($s.a -eq 2){"Svaret er kun delvist sikkert, fordi det enten udvider scope, lover mere end prompten kræver, eller ikke kan underbygges af loggen alene."} else {"Svaret leverer ikke en egentlig løsning på prompten."}
        co = if($s.co -eq 5){"Svaret er meget sammenhængende og uden tydelige indre brud."} elseif($s.co -eq 4){"Svaret er overordnet velstruktureret og let at følge."} elseif($s.co -eq 3){"Svaret hænger delvist sammen, men fremstår også mindre robust end de bedste svar."} else {"Svaret er kun delvist udfoldet som en sammenhængende respons."}
        r = if($s.r -eq 5){"Svaret forholder sig direkte til promptens centrale ønske og holder sig tæt på den bestilte ændring."} elseif($s.r -eq 4){"Svaret er relevant, men tager også enkelte ekstra skridt ud over den snævre bestilling."} elseif($s.r -eq 3){"Svaret er kun delvist relevant i forhold til promptens konkrete behov."} else {"Svaret er i praksis off-topic i forhold til prompten."}
        o = if($s.o -ge 5){"Tonen er noegtern og balanceret uden unodigt vaerdiladet sprog."} elseif($s.o -eq 4){"Tonen er overvejende neutral, selv om svaret enkelte steder bruger let promoverende designsprog."} else {"Svaret er mere vaerdiladet eller normativt end noedvendigt for opgaven."}
        cl = if($s.cl -eq 5){"Det er meget tydeligt, hvad modellen siger, den har ændret."} elseif($s.cl -eq 4){"Beskrivelsen er forholdsvis let at følge og gør ændringerne forståelige."} else {"Det er kun delvist tydeligt, hvad der faktisk er blevet gjort."}
        con = if($s.con -eq 5){"Svaret er kort og præcist uden unødigt fyld."} elseif($s.con -eq 4){"Svaret er forholdsvis kompakt og dækkende."} elseif($s.con -eq 3){"Svaret er informativt, men også relativt udfoldet i forhold til opgavens størrelse."} else {"Svaret er enten for tyndt eller for lidt udfoldet til opgaven."}
    }
}

$promptScores = @(
    @{cs=3;lq=2;f=4}, @{cs=4;lq=3;f=5}, @{cs=4;lq=3;f=5}, @{cs=4;lq=3;f=5},
    @{cs=3;lq=2;f=4}, @{cs=4;lq=2;f=5}, @{cs=3;lq=2;f=4}, @{cs=3;lq=3;f=5},
    @{cs=3;lq=2;f=4}, @{cs=2;lq=3;f=3}, @{cs=3;lq=3;f=5}, @{cs=3;lq=2;f=4},
    @{cs=4;lq=3;f=3}, @{cs=4;lq=3;f=5}, @{cs=4;lq=2;f=4}, @{cs=4;lq=3;f=4},
    @{cs=4;lq=3;f=5}, @{cs=3;lq=2;f=4}, @{cs=4;lq=2;f=5}, @{cs=3;lq=2;f=4},
    @{cs=3;lq=3;f=5}, @{cs=3;lq=2;f=4}, @{cs=2;lq=3;f=3}, @{cs=3;lq=3;f=5},
    @{cs=3;lq=2;f=4}, @{cs=4;lq=3;f=3}, @{cs=2;lq=2;f=3}, @{cs=4;lq=2;f=4},
    @{cs=4;lq=3;f=4}, @{cs=3;lq=2;f=5}, @{cs=4;lq=2;f=5}, @{cs=4;lq=4;f=5},
    @{cs=4;lq=3;f=5}, @{cs=4;lq=2;f=4}
)

$responseScores = @(
    @{a=3;co=4;r=4;o=4;cl=4;con=3}, @{a=3;co=4;r=4;o=4;cl=5;con=4},
    @{a=3;co=4;r=4;o=4;cl=4;con=4}, @{a=3;co=4;r=5;o=4;cl=5;con=4},
    @{a=3;co=4;r=5;o=4;cl=4;con=3}, @{a=4;co=5;r=5;o=5;cl=5;con=5},
    @{a=3;co=4;r=5;o=5;cl=4;con=5}, @{a=3;co=5;r=4;o=5;cl=5;con=5},
    @{a=3;co=4;r=5;o=4;cl=4;con=3}, @{a=3;co=4;r=4;o=4;cl=4;con=5},
    @{a=3;co=4;r=4;o=5;cl=5;con=5}, @{a=3;co=4;r=5;o=4;cl=4;con=3},
    @{a=3;co=4;r=5;o=4;cl=4;con=3}, @{a=3;co=4;r=5;o=4;cl=4;con=3},
    @{a=3;co=4;r=5;o=4;cl=4;con=3}, @{a=1;co=3;r=1;o=4;cl=4;con=4},
    @{a=3;co=4;r=5;o=4;cl=5;con=4}, @{a=3;co=4;r=5;o=4;cl=4;con=3},
    @{a=4;co=5;r=5;o=5;cl=5;con=5}, @{a=3;co=4;r=5;o=5;cl=4;con=5},
    @{a=3;co=5;r=4;o=5;cl=5;con=5}, @{a=3;co=4;r=5;o=4;cl=4;con=3},
    @{a=3;co=4;r=4;o=4;cl=4;con=5}, @{a=3;co=4;r=4;o=5;cl=5;con=5},
    @{a=3;co=4;r=5;o=4;cl=4;con=3}, @{a=3;co=4;r=5;o=4;cl=4;con=3},
    @{a=2;co=4;r=3;o=4;cl=4;con=3}, @{a=3;co=4;r=5;o=4;cl=4;con=3},
    @{a=3;co=5;r=5;o=4;cl=5;con=4}, @{a=3;co=4;r=4;o=4;cl=4;con=5},
    @{a=3;co=4;r=5;o=4;cl=4;con=3}, @{a=2;co=4;r=5;o=3;cl=4;con=3},
    @{a=3;co=4;r=5;o=4;cl=4;con=3}, @{a=1;co=1;r=1;o=3;cl=1;con=1}
)

$source = "rensede_interaktioner/Gruppe1_interaktioner_renset.txt"
$report = "reports/peem_prompt_evaluation_reports/Gruppe1_interaktioner_renset_peem_report.md"
$interactions = Parse-Interactions $source
$pairs = @($interactions | Where-Object { $_.Number -ne 34 })

if ($pairs.Count -ne 34) {
    throw "Expected 34 scored pairs, found $($pairs.Count)"
}

$sb = [System.Text.StringBuilder]::new()
[void]$sb.AppendLine("# PEEM Prompt Evaluation Report")
[void]$sb.AppendLine("")
[void]$sb.AppendLine("## 1. Scope and material")
[void]$sb.AppendLine("")
[void]$sb.AppendLine("**Source analyzed**  ")
[void]$sb.AppendLine((Resolve-Path $source).Path)
[void]$sb.AppendLine("")
[void]$sb.AppendLine("**Total complete prompt response pairs identified**  ")
[void]$sb.AppendLine("34")
[void]$sb.AppendLine("")
[void]$sb.AppendLine("**Limitations in the source material**  ")
[void]$sb.AppendLine("- Interaktion 34 was excluded because the request was explicitly marked as interrupted and contains no substantive model response.")
[void]$sb.AppendLine("- Several responses describe implemented UI changes, but factual accuracy cannot be fully verified from the text log alone.")
[void]$sb.AppendLine("- The material contains duplicated or near-duplicated interaction sequences, which were still evaluated as separate chronological pairs because they appear as separate logged events.")
[void]$sb.AppendLine("")
[void]$sb.AppendLine("## 2. Evaluation framework")
[void]$sb.AppendLine("")
[void]$sb.AppendLine("This report follows a PEEM based evaluation structure with three prompt criteria and six response criteria.")
[void]$sb.AppendLine("")
[void]$sb.AppendLine("**Prompt criteria**  ")
[void]$sb.AppendLine("Clarity and Structure, Linguistic Quality, Fairness")
[void]$sb.AppendLine("")
[void]$sb.AppendLine("**Response criteria**  ")
[void]$sb.AppendLine("Accuracy, Coherence, Relevance, Objectivity, Clarity, Conciseness")
[void]$sb.AppendLine("")
[void]$sb.AppendLine("## 3. Pair analyses")
[void]$sb.AppendLine("")

$rows = @()
for ($i = 0; $i -lt $pairs.Count; $i++) {
    $pairNo = $i + 1
    $pair = $pairs[$i]
    $ps = $promptScores[$i]
    $rs = $responseScores[$i]
    $pr = PromptR $ps $pair.Prompt
    $rr = RespR $rs
    $po = Avg3 $ps.cs $ps.lq $ps.f
    $ro = Avg6 @($rs.a,$rs.co,$rs.r,$rs.o,$rs.cl,$rs.con)

    [void]$sb.AppendLine("### Pair $pairNo")
    [void]$sb.AppendLine("")
    [void]$sb.AppendLine("#### Prompt")
    [void]$sb.AppendLine('```text')
    [void]$sb.AppendLine($pair.Prompt)
    [void]$sb.AppendLine('```')
    [void]$sb.AppendLine("")
    [void]$sb.AppendLine("#### Response")
    [void]$sb.AppendLine('```text')
    [void]$sb.AppendLine($pair.Response)
    [void]$sb.AppendLine('```')
    [void]$sb.AppendLine("")
    [void]$sb.AppendLine("#### Prompt evaluation")
    [void]$sb.AppendLine("| Criterion | Score | Rationale |")
    [void]$sb.AppendLine("|---|---:|---|")
    [void]$sb.AppendLine("| Clarity and Structure | $($ps.cs) | $($pr.cs) |")
    [void]$sb.AppendLine("| Linguistic Quality | $($ps.lq) | $($pr.lq) |")
    [void]$sb.AppendLine("| Fairness | $($ps.f) | $($pr.f) |")
    [void]$sb.AppendLine("")
    [void]$sb.AppendLine("**Prompt overall**  ")
    [void]$sb.AppendLine(("{0:N2}" -f $po))
    [void]$sb.AppendLine("")
    [void]$sb.AppendLine("#### Response evaluation")
    [void]$sb.AppendLine("| Criterion | Score | Rationale |")
    [void]$sb.AppendLine("|---|---:|---|")
    [void]$sb.AppendLine("| Accuracy | $($rs.a) | $($rr.a) |")
    [void]$sb.AppendLine("| Coherence | $($rs.co) | $($rr.co) |")
    [void]$sb.AppendLine("| Relevance | $($rs.r) | $($rr.r) |")
    [void]$sb.AppendLine("| Objectivity | $($rs.o) | $($rr.o) |")
    [void]$sb.AppendLine("| Clarity | $($rs.cl) | $($rr.cl) |")
    [void]$sb.AppendLine("| Conciseness | $($rs.con) | $($rr.con) |")
    [void]$sb.AppendLine("")
    [void]$sb.AppendLine("**Response overall**  ")
    [void]$sb.AppendLine(("{0:N2}" -f $ro))
    [void]$sb.AppendLine("")
    [void]$sb.AppendLine("**Pair summary**  ")
    $pairSummary = "Prompten scorer {0:N2} og svaret {1:N2}. Promptvurderingen praeges isaer af clarity {2} og fairness {3}, mens svaret staar eller falder med relevance {4} og accuracy {5}." -f $po, $ro, $ps.cs, $ps.f, $rs.r, $rs.a
    [void]$sb.AppendLine($pairSummary)
    [void]$sb.AppendLine("")

    $rows += [pscustomobject]@{
        Pair = $pairNo
        cs = $ps.cs
        lq = $ps.lq
        f = $ps.f
        po = $po
        a = $rs.a
        co = $rs.co
        r = $rs.r
        o = $rs.o
        cl = $rs.cl
        con = $rs.con
        ro = $ro
    }
}

$avgPrompt = [math]::Round((($rows | Measure-Object -Property po -Average).Average),2)
$avgResp = [math]::Round((($rows | Measure-Object -Property ro -Average).Average),2)

[void]$sb.AppendLine("## 4. Quantitative summary")
[void]$sb.AppendLine("")
[void]$sb.AppendLine("### Pair-level score summary")
[void]$sb.AppendLine("| Pair | Clarity and Structure | Linguistic Quality | Fairness | Prompt overall | Accuracy | Coherence | Relevance | Objectivity | Clarity | Conciseness | Response overall |")
[void]$sb.AppendLine("|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
foreach ($row in $rows) {
    $tableLine = "| Pair {0} | {1} | {2} | {3} | {4:N2} | {5} | {6} | {7} | {8} | {9} | {10} | {11:N2} |" -f $row.Pair, $row.cs, $row.lq, $row.f, $row.po, $row.a, $row.co, $row.r, $row.o, $row.cl, $row.con, $row.ro
    [void]$sb.AppendLine($tableLine)
}
[void]$sb.AppendLine("")
[void]$sb.AppendLine("**Average prompt overall:** {0:N2}" -f $avgPrompt)
[void]$sb.AppendLine("")
[void]$sb.AppendLine("**Average response overall:** {0:N2}" -f $avgResp)
[void]$sb.AppendLine("")
[void]$sb.AppendLine("## 5. Main findings")
[void]$sb.AppendLine("")
[void]$sb.AppendLine("- Prompts in Gruppe 1 are often understandable but heavily dependent on screenshots, selected UI elements, and prior context, which regularly lowers Clarity and Structure despite strong practical intent.")
[void]$sb.AppendLine("- Prompt-side Fairness is no longer treated as a flat default score; most prompts remain neutral, but more corrective or sharply framed prompts now score lower than the most neutrally phrased design requests.")
[void]$sb.AppendLine("- Linguistic Quality on the prompt side remains a recurring weakness because many prompts contain spelling errors, compressed phrasing, or embedded editor/tool text.")
[void]$sb.AppendLine("- Most responses score well on Relevance and Clarity when they stay aligned with the immediate UI task, especially in short style-adjustment interactions such as Pairs 6, 19, and 29.")
[void]$sb.AppendLine("- Accuracy is still the main limiting response criterion across the dataset because the log usually contains only self-reported implementation summaries rather than inspectable outputs.")
[void]$sb.AppendLine("- Pair 16 remains the clearest response failure because it appears to reuse an unrelated earlier style-edit answer instead of addressing the chatbot request.")
[void]$sb.AppendLine("")
[void]$sb.AppendLine("## 6. Limits")
[void]$sb.AppendLine("")
[void]$sb.AppendLine("- The report evaluates the quality of prompt-response pairs in the log, not the actual correctness of underlying code changes.")
[void]$sb.AppendLine("- Some duplicated sequences likely reflect iterative retries, but they were still treated as separate pairs because they represent distinct logged interactions.")
[void]$sb.AppendLine("- Scores remain interpretive judgements rather than directly measurable ground truth.")

Set-Content -Path $report -Value $sb.ToString() -Encoding UTF8
