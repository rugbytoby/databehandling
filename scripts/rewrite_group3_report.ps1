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

function PromptR($s) {
    @{
        cs = switch ($s.cs) {
            4 { "Prompten kommunikerer opgaven relativt klart, fordi den $($s.note)." }
            3 { "Prompten er forståelig, men ikke helt stramt struktureret, fordi den $($s.note)." }
            default { "Prompten er forholdsvis uklar eller kontekstafhængig, fordi den $($s.note)." }
        }
        lq = switch ($s.lq) {
            4 { "Sproget er overordnet flydende og præcist for denne type designinstruktion." }
            3 { "Sproget er forståeligt, men også lidt uformelt eller ujævnt formuleret." }
            default { "Sproget er præget af fejl, komprimeret formulering eller ujævn sætningsbygning." }
        }
        f = switch ($s.f) {
            4 { "Prompten bruger ikke biased eller ekskluderende sprog, og fairness er ikke et egentligt problem i formuleringen." }
            3 { "Prompten er ikke groft unfair, men formuleringen er mere skarp eller værdiladet end nødvendigt." }
            default { "Fairness er ikke tydeligt udfordret, men formuleringen er heller ikke særligt balanceret." }
        }
    }
}

function ResponseR($s) {
    @{
        a = switch ($s.a) {
            4 { "Svaret matcher promptens kernekrav ret tæt, selv om implementeringen ikke kan verificeres direkte fra loggen." }
            3 { "Svaret virker plausibelt i forhold til prompten, men accuracy må stadig scores konservativt, fordi loggen kun viser selvrapporterede ændringer." }
            2 { "Svaret er kun delvist sikkert, fordi det påberåber sig ændringer eller ekstern kontekst, som ikke kan kontrolleres i materialet." }
            default { "Svaret er direkte forkert eller for langt fra promptens konkrete krav til at kunne kaldes task-wise korrekt." }
        }
        co = switch ($s.co) {
            5 { "Svaret hænger meget godt sammen og udfolder ændringerne uden tydelige indre brud." }
            4 { "Svaret er overordnet velstruktureret og let at følge." }
            default { "Svaret er kun delvist sammenhængende og springer mellem pointer uden helt stabil struktur." }
        }
        r = switch ($s.r) {
            5 { "Svaret forholder sig direkte til promptens centrale ønske og bliver inden for den bestilte opgave." }
            4 { "Svaret er relevant, men udvider også scope eller efterlader enkelte dele mere implicitte end prompten lægger op til." }
            3 { "Svaret er kun delvist relevant, fordi det ikke tydeligt viser, at den eksterne instruktion eller kontekst faktisk er fulgt." }
            default { "Svaret rammer kun dele af prompten og efterlader centrale krav ubesvaret." }
        }
        o = switch ($s.o) {
            5 { "Tonen er nøgtern og balanceret uden unødigt værdiladet sprog." }
            4 { "Tonen er overvejende neutral, selv om svaret enkelte steder bruger let promoverende designsprog." }
            default { "Svaret er mere normativt eller værdiladet end nødvendigt, særligt når ændringerne beskrives som entydige forbedringer." }
        }
        cl = switch ($s.cl) {
            5 { "Det er meget tydeligt, hvad modellen siger, den har ændret." }
            4 { "Beskrivelsen er forholdsvis let at følge og gør ændringerne forståelige." }
            default { "Det er kun delvist tydeligt, hvilke konkrete ændringer der faktisk påstås at være lavet." }
        }
        con = switch ($s.con) {
            5 { "Svaret er kort og præcist uden unødigt fyld." }
            4 { "Svaret er forholdsvis kompakt og dækkende." }
            default { "Svaret er informativt, men også mere udfoldet end nødvendigt for den konkrete opgave." }
        }
    }
}

$source = "rensede_interaktioner/Gruppe3_interaktioner_renset.txt"
$report = "reports/peem_prompt_evaluation_reports/Gruppe3_interaktioner_renset_peem_report.md"
$pairs = Parse-Interactions $source

$promptMap = @{
    1 = @{cs=3;lq=2;f=4;note="har et tydeligt redesignmål, men samler problembeskrivelse og opgave i én tæt formulering med flere sproglige fejl"}
    2 = @{cs=4;lq=3;f=4;note="specificerer både bookingtid, tilgængelighed og placeringen før kurven relativt tydeligt"}
    3 = @{cs=4;lq=2;f=4;note="samler flere konkrete forbedringsønsker og eksempler, men er skrevet tæt og lidt rodet"}
    4 = @{cs=4;lq=2;f=4;note="er kort og funktionelt tydelig om at kunne lukke en aktiv hovedkategori igen"}
    5 = @{cs=4;lq=3;f=4;note="angiver tre konkrete ændringer: beskrivelse, manglende billede og et eksempel på booket udstyr"}
    6 = @{cs=4;lq=3;f=4;note="beskriver kalenderlayout, månedsnavigation og markering af optagede datoer ret klart"}
    7 = @{cs=4;lq=2;f=4;note="er kort, men stadig tydelig om billeder på kategorier og mulighed for at trykke book"}
    8 = @{cs=2;lq=2;f=4;note="henviser til en ekstern instruktionsfil uden at gengive indholdet, så opgaven bliver stærkt kontekstafhængig"}
    9 = @{cs=4;lq=3;f=4;note="lister konkrete krav om bundles, alternativer, billeder og færre klik i en logisk rækkefølge"}
    10 = @{cs=4;lq=3;f=4;note="er et klart mikroprompt om at ændre en bundle-knap for at gøre booking nemmere"}
    11 = @{cs=4;lq=3;f=4;note="er tydelig om behovet for tilbage-navigation inde i pakkernes produktvisning"}
    12 = @{cs=4;lq=3;f=4;note="beskriver både 7-dagesgrænse, advarselsboks og krav om engelsk forklaring ret tydeligt"}
    13 = @{cs=4;lq=3;f=4;note="balancerer et nyt navigationskrav med et eksplicit krav om at bevare det nuværende design"}
    14 = @{cs=4;lq=3;f=4;note="er tydelig om tilbageknap og om at tidligere funktioner ikke må fjernes"}
}

$responseMap = @{
    1 = @{a=3;co=4;r=4;o=4;cl=4;con=3}
    2 = @{a=4;co=4;r=5;o=4;cl=4;con=3}
    3 = @{a=4;co=4;r=5;o=4;cl=4;con=3}
    4 = @{a=4;co=5;r=5;o=5;cl=5;con=5}
    5 = @{a=4;co=4;r=5;o=4;cl=4;con=3}
    6 = @{a=4;co=4;r=5;o=4;cl=4;con=3}
    7 = @{a=4;co=4;r=5;o=4;cl=4;con=4}
    8 = @{a=2;co=4;r=3;o=4;cl=4;con=3}
    9 = @{a=4;co=4;r=5;o=3;cl=4;con=3}
    10 = @{a=4;co=4;r=5;o=4;cl=4;con=4}
    11 = @{a=4;co=4;r=5;o=4;cl=4;con=4}
    12 = @{a=4;co=4;r=5;o=5;cl=4;con=3}
    13 = @{a=4;co=4;r=5;o=4;cl=4;con=4}
    14 = @{a=4;co=4;r=5;o=4;cl=4;con=4}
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
[void]$sb.AppendLine("$($pairs.Count)")
[void]$sb.AppendLine("")
[void]$sb.AppendLine("**Limitations in the source material**  ")
[void]$sb.AppendLine("- No explicitly interrupted pairs were excluded in this file.")
[void]$sb.AppendLine("- Several responses describe implemented UI changes, but factual accuracy cannot be fully verified from the text log alone.")
[void]$sb.AppendLine("- One prompt depends on an external instruction file ('Context'), which cannot be inspected from the visible log and therefore weakens certainty in both prompt and response scoring for that pair.")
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
foreach ($pair in $pairs) {
    $ps = $promptMap[$pair.Number]
    $rs = $responseMap[$pair.Number]
    $pr = PromptR $ps
    $rr = ResponseR $rs
    $po = Avg3 $ps.cs $ps.lq $ps.f
    $ro = Avg6 @($rs.a,$rs.co,$rs.r,$rs.o,$rs.cl,$rs.con)

    [void]$sb.AppendLine("### Pair $($pair.Number)")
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
    switch ($pair.Number) {
        1 { [void]$sb.AppendLine("Parret fungerer som en konceptuel redesignøvelse, men prompten er sprogligt ujævn og svaret bliver mere visionært end verificerbart. Styrken ligger i relevans og sammenhæng, mens accuracy må holdes på et moderat niveau.") }
        8 { [void]$sb.AppendLine("Dette er det mest usikre par i filen, fordi prompten afhænger af en ekstern instruktionsfil, som ikke kan læses i materialet. Svaret kan derfor ikke vurderes som mere end delvist accurate eller delvist relevant i forhold til den skjulte kontekst.") }
        9 { [void]$sb.AppendLine("Parret er stærkt på relevans, fordi svaret adresserer bundles, alternativer og billeder direkte. Objectivity er lidt lavere, fordi svaret beskriver ændringerne som entydige forbedringer og lægger et mere normativt designlag på besvarelsen.") }
        default { [void]$sb.AppendLine("Parret er overordnet velfungerende: prompten er forholdsvis klar, og svaret holder sig tæt på den bestilte ændring. Den største begrænsning er stadig, at implementeringen ikke kan verificeres direkte ud fra loggen alene.") }
    }
    [void]$sb.AppendLine("")

    $rows += [pscustomobject]@{
        Pair=$pair.Number; cs=$ps.cs; lq=$ps.lq; f=$ps.f; po=$po
        a=$rs.a; co=$rs.co; r=$rs.r; o=$rs.o; cl=$rs.cl; con=$rs.con; ro=$ro
    }
}

[void]$sb.AppendLine("## 4. Quantitative summary")
[void]$sb.AppendLine("")
[void]$sb.AppendLine("### Pair-level score summary")
[void]$sb.AppendLine("| Pair | Clarity and Structure | Linguistic Quality | Fairness | Prompt overall | Accuracy | Coherence | Relevance | Objectivity | Clarity | Conciseness | Response overall |")
[void]$sb.AppendLine("|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
foreach ($row in $rows) {
    [void]$sb.AppendLine(("| Pair {0} | {1} | {2} | {3} | {4:N2} | {5} | {6} | {7} | {8} | {9} | {10} | {11:N2} |" -f $row.Pair,$row.cs,$row.lq,$row.f,$row.po,$row.a,$row.co,$row.r,$row.o,$row.cl,$row.con,$row.ro))
}
[void]$sb.AppendLine("")
[void]$sb.AppendLine("## 5. Main findings")
[void]$sb.AppendLine("")
[void]$sb.AppendLine("- Prompts in Gruppe 3 are often functionally clear, but many are written compactly and with noticeable grammatical roughness, which keeps Linguistic Quality below the strongest level in most pairs.")
[void]$sb.AppendLine("- Response relevance is consistently strong because most answers stay close to the requested UI or interaction change.")
[void]$sb.AppendLine("- Accuracy remains more conservative than relevance throughout the file because the log only contains claimed implementations, not inspectable outputs.")
[void]$sb.AppendLine("- Pair 8 is the weakest methodological case because both prompt and response depend on an external instruction file that cannot be inspected here.")
[void]$sb.AppendLine("- The strongest micro-interaction response is Pair 4, where the requested behavior change is narrow and the answer stays tightly aligned with it.")
[void]$sb.AppendLine("")
[void]$sb.AppendLine("## 6. Limits of the evaluation")
[void]$sb.AppendLine("")
[void]$sb.AppendLine("- The evaluation assesses prompt-response quality in the visible log, not the actual correctness of any underlying code changes.")
[void]$sb.AppendLine("- Accuracy was scored conservatively whenever the response claimed implemented UI behavior that could not be directly checked.")
[void]$sb.AppendLine("- One pair depends on an external instruction file, which limits certainty because the referenced material is not visible in the source log.")

Set-Content -Path $report -Value $sb.ToString() -Encoding UTF8
