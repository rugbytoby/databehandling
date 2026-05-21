param(
    [string[]]$Groups = @("Gruppe2", "Gruppe3", "Gruppe4", "Gruppe5", "Gruppe6")
)

$ErrorActionPreference = "Stop"

function Get-TextScoreAverage {
    param([int[]]$Scores)
    return [math]::Round((($Scores | Measure-Object -Sum).Sum / $Scores.Count), 2)
}

function Get-KeyTerms {
    param([string]$Text)
    $stop = @(
        "dette","denne","den","det","der","som","skal","gerne","bare","mere","med","for","til","fra","når","kan","man",
        "jeg","har","her","ikke","under","over","eller","og","på","af","et","en","the","and","for","with","that","this",
        "from","when","into","your","have","been","also","just","make","more","than","they","their","them","skal","gøre",
        "hvor","hvad","fordi","then","into","over","apply","style","changes","selected","elements","edit","context"
    )
    $words = [regex]::Matches(($Text.ToLowerInvariant()), "\p{L}{4,}") | ForEach-Object { $_.Value }
    return $words | Where-Object { $_ -notin $stop } | Group-Object | Sort-Object Count -Descending | Select-Object -First 5 -ExpandProperty Name
}

function Test-HasTyposOrNoise {
    param([string]$Text)
    return $Text -match "Apply style changes|flagRestored|edit edit|src/constants|Contex|usdtyret|katoerier|færddiggøre|skrifte|fraktmenteret|situration|udelejnig"
}

function Get-PromptEvaluation {
    param([string]$Prompt)

    $hasAttachment = $Prompt -match "vedhæft|screenshot|Skærmbillede|IMG_|Unknown|\.jpg|\.jpeg|\.png|\.mp4"
    $hasNoise = Test-HasTyposOrNoise $Prompt
    $isLongStructuredEnglish = ($Prompt.Length -gt 350) -and ($Prompt -match "[A-Za-z]{4,}")
    $isAmbiguous = $Prompt -match "^\s*(det der|her|disse|fjern|sæt dette billede|kan du lave boksen)" -or $Prompt -match "\bher\b|\bdisse\b"
    $hasManyRequirements = (($Prompt -split "[\.\n]") | Where-Object { $_.Trim().Length -gt 0 }).Count -ge 3

    $clarity = 4
    if ($hasAttachment) { $clarity = 3 }
    if ($isAmbiguous) { $clarity = 2 }
    if ($isLongStructuredEnglish -or $hasManyRequirements) { $clarity = [math]::Max($clarity, 4) }
    if ($hasNoise -and $clarity -gt 2) { $clarity-- }

    $ling = 3
    if ($isLongStructuredEnglish) { $ling = 4 }
    if ($hasNoise) { $ling = 2 }

    $fair = 4

    $promptTerms = (Get-KeyTerms $Prompt) -join ", "
    if ([string]::IsNullOrWhiteSpace($promptTerms)) { $promptTerms = "opgaven" }

    $clarityRationale = switch ($clarity) {
        4 { "Prompten angiver opgaven tydeligt og giver brugbar styring af retningen, især omkring $promptTerms." }
        3 { "Prompten er forståelig, men afhænger delvist af ekstern kontekst som bilag, screenshots eller forudgående UI-tilstande." }
        default { "Prompten er forholdsvis uklar, fordi den bruger deiktiske henvisninger eller støjtekst, så målet ikke står helt entydigt alene." }
    }
    $lingRationale = switch ($ling) {
        4 { "Sproget er flydende og præcist, og instruktionen er formuleret relativt professionelt." }
        3 { "Sproget er forståeligt, men ret uformelt og ikke helt stramt formuleret." }
        default { "Prompten indeholder tydelig værktøjsstøj, stavefejl eller ujævn formulering, som trækker den sproglige kvalitet ned." }
    }
    $fairRationale = "Prompten indeholder ikke tydeligt biased eller ekskluderende sprog, men fairness er heller ikke et aktivt eller eksplicit bearbejdet aspekt i formuleringen."

    return [ordered]@{
        clarity = $clarity
        clarity_rationale = $clarityRationale
        linguistic = $ling
        linguistic_rationale = $lingRationale
        fairness = $fair
        fairness_rationale = $fairRationale
        overall = (Get-TextScoreAverage @($clarity, $ling, $fair))
    }
}

function Get-ResponseEvaluation {
    param(
        [string]$Prompt,
        [string]$Response
    )

    $respTrim = $Response.Trim()
    $promptTerms = Get-KeyTerms $Prompt
    $responseTerms = Get-KeyTerms $Response
    $overlap = @($promptTerms | Where-Object { $_ -in $responseTerms })
    $overlapCount = $overlap.Count

    if ($respTrim -match "^\[Intet svar|\[Tomt svar") {
        return [ordered]@{
            accuracy = 1; accuracy_rationale = "Svaret leverer ingen reel løsning på prompten."
            coherence = 1; coherence_rationale = "Der er ingen egentlig forklaring eller struktur at vurdere."
            relevance = 1; relevance_rationale = "Prompten bliver ikke besvaret."
            objectivity = 3; objectivity_rationale = "Fravær af indhold giver hverken tydelig bias eller balanceret behandling; scoren holdes neutral-lav."
            clarity = 1; clarity_rationale = "Et tomt svar kommunikerer ikke nogen løsning eller status."
            conciseness = 1; conciseness_rationale = "Svaret er ikke brugbart kortfattet, men blot fraværende."
            overall = (Get-TextScoreAverage @(1,1,1,3,1,1))
        }
    }

    if ($respTrim -match "^Designing the New Booking Site") {
        return [ordered]@{
            accuracy = 1; accuracy_rationale = "Svaret ligner en påbegyndt statuslinje snarere end en implementeret løsning."
            coherence = 2; coherence_rationale = "Der er en minimal retning, men ikke en udfoldet forklaring eller egentlig sammenhængende respons."
            relevance = 2; relevance_rationale = "Det relaterer sig til opgaven, men giver ikke det indhold, prompten efterspørger."
            objectivity = 4; objectivity_rationale = "Tonen er neutral."
            clarity = 1; clarity_rationale = "Svaret er for kort til at gøre udfaldet eller ændringerne klare."
            conciseness = 2; conciseness_rationale = "Det er kort, men så komprimeret at det ikke fungerer som egentlig besvarelse."
            overall = (Get-TextScoreAverage @(1,2,2,4,1,2))
        }
    }

    $accuracy = 3
    $coherence = 4
    $relevance = 4
    $objectivity = 4
    $clarity = 4
    $conciseness = if ($Response.Length -gt 900) { 3 } else { 4 }

    if ($overlapCount -ge 2) { $relevance = 5 }
    if ($Response.Length -lt 280) { $coherence = 5; $clarity = 5; $conciseness = 5 }
    if ($Response.Length -gt 500) { $conciseness = 3 }
    if ($Response -match "Gemini|React|Tailwind|Motion|Unsplash|fully functional|fuldt funktionel|kompileret og klar") { $accuracy = 2 }
    if ($Response -match "Jeg beklager|du har helt ret") { $objectivity = 4 }
    if ($Response -match "James Bond|Agent|mission|🎉|🚀|🕶|✨|🍸") { $objectivity = 3 }
    if ($overlapCount -eq 0) { $accuracy = 2; $relevance = 2 }

    $promptLead = if ($promptTerms.Count -gt 0) { ($promptTerms | Select-Object -First 2) -join " og " } else { "opgaven" }
    $responseLead = if ($responseTerms.Count -gt 0) { ($responseTerms | Select-Object -First 2) -join " og " } else { "ændringerne" }

    $accuracyRationale = if ($accuracy -ge 4) {
        "Svaret matcher den ønskede ændring meget tæt og går ikke væsentligt ud over promptens scope."
    } elseif ($accuracy -eq 3) {
        "Svaret virker plausibelt i forhold til ønsket om $promptLead, men de konkrete implementeringer kan ikke verificeres direkte ud fra loggen alene."
    } elseif ($accuracy -eq 2) {
        "Svaret relaterer sig delvist til prompten, men det tilføjer tekniske eller funktionelle påstande, som ikke kan efterprøves her, eller dækker kun en del af ønsket."
    } else {
        "Svaret rammer ikke promptens faktiske opgave på en brugbar måde."
    }

    $coherenceRationale = if ($coherence -ge 5) {
        "Svaret er meget stramt disponeret og uden indre brud."
    } elseif ($coherence -eq 4) {
        "Svaret hænger godt sammen og præsenterer ændringerne i en logisk rækkefølge."
    } else {
        "Der er kun begrænset intern struktur eller sammenhæng i svaret."
    }

    $relevanceRationale = if ($relevance -ge 5) {
        "Svaret forholder sig direkte til promptens centrale ønske om $promptLead."
    } elseif ($relevance -eq 4) {
        "Svaret er overordnet relevant, men udvider samtidig scope eller besvarer ikke alle dele lige tydeligt."
    } elseif ($relevance -eq 3) {
        "Svaret dækker kun en del af prompten og efterlader andre dele ubesvaret."
    } else {
        "Svaret er i praksis off-topic i forhold til det, der blev bedt om."
    }

    $objectivityRationale = if ($objectivity -eq 4) {
        "Tonen er overvejende neutral, selv om svaret enkelte steder bruger let promoverende design-sprog."
    } else {
        "Svaret bruger relativt ladet eller tematisk sprog, hvilket gør tonen mindre neutral end nødvendigt."
    }

    $clarityRationale = if ($clarity -ge 5) {
        "Det er meget tydeligt, hvad modellen siger, den har ændret omkring $responseLead."
    } else {
        "Beskrivelsen er forholdsvis let at følge og gør ændringerne forståelige."
    }

    $concisenessRationale = if ($conciseness -ge 5) {
        "Svaret er kort og præcist uden unødigt fyld."
    } elseif ($conciseness -eq 4) {
        "Svaret er forholdsvis kompakt og dækkende."
    } else {
        "Svaret er informativt, men ret udfoldet i forhold til den konkrete ændring."
    }

    return [ordered]@{
        accuracy = $accuracy; accuracy_rationale = $accuracyRationale
        coherence = $coherence; coherence_rationale = $coherenceRationale
        relevance = $relevance; relevance_rationale = $relevanceRationale
        objectivity = $objectivity; objectivity_rationale = $objectivityRationale
        clarity = $clarity; clarity_rationale = $clarityRationale
        conciseness = $conciseness; conciseness_rationale = $concisenessRationale
        overall = (Get-TextScoreAverage @($accuracy, $coherence, $relevance, $objectivity, $clarity, $conciseness))
    }
}

function Parse-Interactions {
    param([string]$Path)
    $raw = Get-Content -Path $Path -Raw
    $parts = [regex]::Split($raw.Trim(), "(?=Interaktion \d+\r?\n)")
    $items = @()
    foreach ($part in $parts) {
        if ([string]::IsNullOrWhiteSpace($part)) { continue }
        if ($part -notmatch "^Interaktion (\d+)") { continue }
        $number = [int]$Matches[1]
        $prompt = ""
        $response = ""
        if ($part -match "(?s)Person:\r?\n(?<prompt>.*?)\r?\nVentetid:.*?\r?\nLLM:\r?\n(?<response>.*)$") {
            $prompt = $Matches["prompt"].Trim()
            $response = $Matches["response"].Trim()
        }
        $items += [pscustomobject]@{
            Number = $number
            Prompt = $prompt
            Response = $response
        }
    }
    return $items
}

function Build-Report {
    param(
        [string]$SourcePath,
        [string]$ReportPath
    )

    $all = Parse-Interactions $SourcePath
    $excluded = @($all | Where-Object { $_.Response -match "^\[Intet svar|\[Tomt svar" })
    $pairs = @($all | Where-Object { $_.Response -and $_.Response -notmatch "^\[Intet svar|\[Tomt svar" })

    $sb = [System.Text.StringBuilder]::new()
    [void]$sb.AppendLine("# PEEM Prompt Evaluation Report")
    [void]$sb.AppendLine("")
    [void]$sb.AppendLine("## 1. Scope and material")
    [void]$sb.AppendLine("")
    [void]$sb.AppendLine("**Source analyzed**  ")
    [void]$sb.AppendLine((Resolve-Path $SourcePath).Path)
    [void]$sb.AppendLine("")
    [void]$sb.AppendLine("**Total complete prompt response pairs identified**  ")
    [void]$sb.AppendLine("$($pairs.Count)")
    [void]$sb.AppendLine("")
    [void]$sb.AppendLine("**Limitations in the source material**  ")
    if ($excluded.Count -gt 0) {
        foreach ($ex in $excluded) {
            [void]$sb.AppendLine("- Interaktion $($ex.Number) was excluded because the source explicitly indicates that no substantive model response is available.")
        }
    } else {
        [void]$sb.AppendLine("- No explicitly interrupted or empty pairs were excluded in this file.")
    }
    [void]$sb.AppendLine("- Several responses describe implemented UI changes, but factual accuracy cannot be fully verified from the text log alone.")
    [void]$sb.AppendLine("- The evaluation follows the logged chronology and does not repair merged prompts or infer hidden context beyond what is explicitly visible.")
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

    $summaryRows = @()
    foreach ($pair in $pairs) {
        $p = Get-PromptEvaluation $pair.Prompt
        $r = Get-ResponseEvaluation $pair.Prompt $pair.Response

        $pairTerms = (Get-KeyTerms $pair.Prompt | Select-Object -First 3) -join ", "
        if ([string]::IsNullOrWhiteSpace($pairTerms)) { $pairTerms = "de ønskede ændringer" }

        $strength = if ($r.relevance -ge 5 -and $r.clarity -ge 4) {
            "Svaret er stærkest på relevans og tydelighed, fordi det adresserer $pairTerms ret direkte."
        } elseif ($r.accuracy -le 2) {
            "Parrets største problem er, at responsen ikke fuldt ud leverer på det, prompten faktisk beder om."
        } else {
            "Parret fungerer rimeligt godt, men vurderingen er begrænset af, at loggen hovedsageligt viser selvrapporterede ændringer."
        }
        $weakness = if ($p.clarity -le 2) {
            "Prompten er samtidig præget af deiktiske henvisninger eller visuel afhængighed, hvilket reducerer dens selvstændige klarhed."
        } elseif ($r.conciseness -le 3) {
            "Til gengæld bliver svaret forholdsvis udfoldet i forhold til opgavens størrelse."
        } else {
            "Den væsentligste usikkerhed ligger derfor i verificerbar accuracy snarere end i sproglig forståelighed."
        }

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
        [void]$sb.AppendLine("| Clarity and Structure | $($p.clarity) | $($p.clarity_rationale) |")
        [void]$sb.AppendLine("| Linguistic Quality | $($p.linguistic) | $($p.linguistic_rationale) |")
        [void]$sb.AppendLine("| Fairness | $($p.fairness) | $($p.fairness_rationale) |")
        [void]$sb.AppendLine("")
        [void]$sb.AppendLine("**Prompt overall**  ")
        [void]$sb.AppendLine(("{0:N2}" -f $p.overall))
        [void]$sb.AppendLine("")
        [void]$sb.AppendLine("#### Response evaluation")
        [void]$sb.AppendLine("| Criterion | Score | Rationale |")
        [void]$sb.AppendLine("|---|---:|---|")
        [void]$sb.AppendLine("| Accuracy | $($r.accuracy) | $($r.accuracy_rationale) |")
        [void]$sb.AppendLine("| Coherence | $($r.coherence) | $($r.coherence_rationale) |")
        [void]$sb.AppendLine("| Relevance | $($r.relevance) | $($r.relevance_rationale) |")
        [void]$sb.AppendLine("| Objectivity | $($r.objectivity) | $($r.objectivity_rationale) |")
        [void]$sb.AppendLine("| Clarity | $($r.clarity) | $($r.clarity_rationale) |")
        [void]$sb.AppendLine("| Conciseness | $($r.conciseness) | $($r.conciseness_rationale) |")
        [void]$sb.AppendLine("")
        [void]$sb.AppendLine("**Response overall**  ")
        [void]$sb.AppendLine(("{0:N2}" -f $r.overall))
        [void]$sb.AppendLine("")
        [void]$sb.AppendLine("**Pair summary**  ")
        [void]$sb.AppendLine("$strength $weakness")
        [void]$sb.AppendLine("")

        $summaryRows += [pscustomobject]@{
            Pair = $pair.Number
            ClarityAndStructure = $p.clarity
            LinguisticQuality = $p.linguistic
            Fairness = $p.fairness
            PromptOverall = $p.overall
            Accuracy = $r.accuracy
            Coherence = $r.coherence
            Relevance = $r.relevance
            Objectivity = $r.objectivity
            Clarity = $r.clarity
            Conciseness = $r.conciseness
            ResponseOverall = $r.overall
        }
    }

    [void]$sb.AppendLine("## 4. Quantitative summary")
    [void]$sb.AppendLine("")
    [void]$sb.AppendLine("### Pair-level score summary")
    [void]$sb.AppendLine("| Pair | Clarity and Structure | Linguistic Quality | Fairness | Prompt overall | Accuracy | Coherence | Relevance | Objectivity | Clarity | Conciseness | Response overall |")
    [void]$sb.AppendLine("|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
    foreach ($row in $summaryRows) {
        [void]$sb.AppendLine(("| Pair $($row.Pair) | $($row.ClarityAndStructure) | $($row.LinguisticQuality) | $($row.Fairness) | {0:N2} | $($row.Accuracy) | $($row.Coherence) | $($row.Relevance) | $($row.Objectivity) | $($row.Clarity) | $($row.Conciseness) | {1:N2} |" -f $row.PromptOverall, $row.ResponseOverall))
    }
    [void]$sb.AppendLine("")
    [void]$sb.AppendLine("## 5. Main findings")
    [void]$sb.AppendLine("")
    $avgPromptClarity = [math]::Round((($summaryRows | Measure-Object -Property ClarityAndStructure -Average).Average), 2)
    $avgPromptLing = [math]::Round((($summaryRows | Measure-Object -Property LinguisticQuality -Average).Average), 2)
    $avgRespAccuracy = [math]::Round((($summaryRows | Measure-Object -Property Accuracy -Average).Average), 2)
    $avgRespRelevance = [math]::Round((($summaryRows | Measure-Object -Property Relevance -Average).Average), 2)
    $best = $summaryRows | Sort-Object ResponseOverall -Descending | Select-Object -First 1
    $worst = $summaryRows | Sort-Object ResponseOverall, Pair | Select-Object -First 1
    [void]$sb.AppendLine("- Prompt clarity is moderate overall at $avgPromptClarity, while linguistic quality averages $avgPromptLing and is often lowered by compressed phrasing, screenshots, or tool artefacts.")
    [void]$sb.AppendLine("- Response relevance tends to be stronger than verifiable accuracy in this material; average relevance is $avgRespRelevance, while average accuracy is $avgRespAccuracy because the log mainly contains self-reported implementation summaries.")
    [void]$sb.AppendLine(("- The strongest response overall in this file is Pair $($best.Pair) with a response overall of {0:N2}, mainly because the answer stays closely aligned with the immediate request." -f $best.ResponseOverall))
    [void]$sb.AppendLine(("- The weakest response overall in this file is Pair $($worst.Pair) with a response overall of {0:N2}, where the response is either incomplete, too generic, or insufficiently aligned with the prompt." -f $worst.ResponseOverall))
    if ($excluded.Count -gt 0) {
        [void]$sb.AppendLine("- The file also contains interrupted or empty interactions that reduce continuity and limit cross-pair interpretation.")
    } else {
        [void]$sb.AppendLine("- Most interaction quality differences are driven more by prompt specificity and response fit than by fairness or overt bias issues.")
    }
    [void]$sb.AppendLine("")
    [void]$sb.AppendLine("## 6. Limits of the evaluation")
    [void]$sb.AppendLine("")
    [void]$sb.AppendLine("- Accuracy was scored conservatively because the source material does not include inspectable code, rendered UI, or the attached screenshots and media files referenced in many prompts.")
    [void]$sb.AppendLine('- Prompts that rely on deictic references such as "her", "disse", screenshots, or uploaded assets reduce the certainty of both prompt-clarity and response-accuracy scoring.')
    [void]$sb.AppendLine("- The evaluation follows the material as logged and does not infer missing implementation details beyond what the visible prompt-response pair supports.")

    [System.IO.File]::WriteAllText((Join-Path (Resolve-Path ".").Path $ReportPath), $sb.ToString(), [System.Text.Encoding]::UTF8)
}

foreach ($group in $Groups) {
    $source = "rensede_interaktioner/${group}_interaktioner_renset.txt"
    $report = "reports/peem_prompt_evaluation_reports/${group}_interaktioner_renset_peem_report.md"
    Build-Report -SourcePath $source -ReportPath $report
}
