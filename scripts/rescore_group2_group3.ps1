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

function Avg3([int]$a,[int]$b,[int]$c) {
    return [math]::Round((($a+$b+$c)/3),2)
}

function Avg6([int[]]$s) {
    return [math]::Round((($s | Measure-Object -Sum).Sum / 6),2)
}

$config = @{
    "Gruppe2" = @{
        source = "rensede_interaktioner/Gruppe2_interaktioner_renset.txt"
        report = "reports/peem_prompt_evaluation_reports/Gruppe2_interaktioner_renset_peem_report.md"
        exclude = @(4)
        prompt = @{
            1 = @{ cs=3; lq=2; f=4; note="afhæ¦nger stæ¦rkt af flere screenshots og en bestemt kliksti" }
            2 = @{ cs=4; lq=4; f=4; note="er kort, præ¦cis og klart afgræ¦nset mod AAU-brandet" }
            3 = @{ cs=4; lq=3; f=4; note="samler flere konkrete delopgaver i et forstæ¥eligt, men lidt ujæ¦vnt prompt" }
            5 = @{ cs=4; lq=3; f=4; note="angiver flere funktionelle krav ret tydeligt trods tung formulering" }
            6 = @{ cs=4; lq=3; f=4; note="specificerer bæ¥de adresse, lokationer og lagerinformation relativt klart" }
            7 = @{ cs=4; lq=3; f=4; note="beskriver æ¸nsket dato-flow og popupfunktion rimeligt tydeligt" }
            8 = @{ cs=4; lq=3; f=4; note="er kort, konkret og nem at forstæ¥" }
            9 = @{ cs=4; lq=3; f=4; note="er tydeligt om bæ¥de bestillingshistorik og gemte templates" }
            10 = @{ cs=4; lq=2; f=3; note="er funktionelt klart, men bruger mere væ¦rdiladet sprog med ord som 'useless'" }
            11 = @{ cs=3; lq=2; f=4; note="samler flere smæ¥ rettelser i æ©n ujæ¦vn sæ¦tning med stavefejl" }
            12 = @{ cs=2; lq=3; f=4; note="er deiktisk og kræ¦ver visuel kontekst for at væ¦re entydigt" }
        }
        response = @{
            1 = @{ a=3; co=4; r=5; o=4; cl=4; con=3; note="dæ¦kker hovedretningen godt, men læ¦gger ogsæ¥ ekstra tekniske detaljer ovenpæ¥" }
            2 = @{ a=2; co=4; r=5; o=3; cl=4; con=3; note="er relevant, men ret skræ¥sikker om ekstern brandmatch uden verificerbar evidens" }
            3 = @{ a=3; co=4; r=4; o=4; cl=4; con=3; note="besvarer æ¸nsket rimeligt bredt, men kun delvist i forhold til alle kategorier" }
            5 = @{ a=3; co=4; r=5; o=4; cl=4; con=3; note="rammer de fleste funktionelle krav, men verificerbarheden er begræ¦nset" }
            6 = @{ a=4; co=4; r=5; o=4; cl=4; con=4; note="fæ¸lger prompten tæ¦t og er forholdsvis præ¦cis om lokationslager" }
            7 = @{ a=3; co=4; r=5; o=4; cl=4; con=3; note="er direkte relevant for datovalg og tilgæ¦ngelighed, men udfolder ogsæ¥ ekstra logik" }
            8 = @{ a=3; co=4; r=5; o=4; cl=4; con=4; note="læ¸ser den bestilte profilside klart og uden stæ¸rre sidespor" }
            9 = @{ a=3; co=4; r=5; o=4; cl=4; con=4; note="adresserer begge æ¸nskede profilfunktioner ret direkte" }
            10 = @{ a=4; co=5; r=5; o=4; cl=5; con=5; note="er en meget tæ¦t og enkel respons pæ¥ en afgræ¦nset style-opgave" }
            11 = @{ a=3; co=4; r=5; o=4; cl=4; con=4; note="dæ¦kker alle tre efterspurgte justeringer, men kan ikke verificeres direkte" }
            12 = @{ a=3; co=5; r=5; o=5; cl=5; con=5; note="er meget klar og fæ¸lger den sandsynlige fortolkning af den markerede profilkomponent" }
        }
    }
    "Gruppe3" = @{
        source = "rensede_interaktioner/Gruppe3_interaktioner_renset.txt"
        report = "reports/peem_prompt_evaluation_reports/Gruppe3_interaktioner_renset_peem_report.md"
        exclude = @()
        prompt = @{
            1 = @{ cs=4; lq=2; f=4; note="har et klart overordnet redesignmæ¥l, men er sprogligt ujæ¦vnt og kompakt" }
            2 = @{ cs=4; lq=3; f=4; note="er relativt tydeligt om bookingflow og tidsrum" }
            3 = @{ cs=4; lq=2; f=4; note="indeholder flere konkrete æ¸nsker, men er sprogligt tæ¦t og lidt rodet sat op" }
            4 = @{ cs=3; lq=3; f=4; note="er forstæ¥eligt, men formuleringen er lidt knudret og kunne væ¦re mere præ¦cis" }
            5 = @{ cs=4; lq=3; f=4; note="samler tre konkrete krav pæ¥ en forholdsvis tydelig mæ¥de" }
            6 = @{ cs=4; lq=3; f=4; note="specificerer kalenderdesignet og markering af optaget-dage ret klart" }
            7 = @{ cs=4; lq=2; f=4; note="er kort og funktionelt, men sprogligt ujæ¦vn" }
            8 = @{ cs=2; lq=2; f=4; note="er meget afhæ¦ngig af en ukendt instruktionsfil og dermed strukturelt svag" }
            9 = @{ cs=4; lq=3; f=4; note="er lang, men velafgræ¦nset omkring bundles, billeder og klikreduktion" }
            10 = @{ cs=4; lq=3; f=4; note="er et klart mikroprompt om en enkelt bundle-knap" }
            11 = @{ cs=4; lq=3; f=4; note="er tydeligt om tilbage-navigation i bundlevisningen" }
            12 = @{ cs=4; lq=3; f=4; note="specificerer bæ¥de varighedsgræ¦nse og sproget i advarslen ret klart" }
            13 = @{ cs=4; lq=3; f=4; note="balancerer et nyt krav med et tydeligt krav om at bevare eksisterende design" }
            14 = @{ cs=4; lq=3; f=4; note="gentager navigationkravet og præ¦ciserer, at tidligere funktioner skal bevares" }
        }
        response = @{
            1 = @{ a=3; co=4; r=4; o=4; cl=4; con=3; note="svarer som et konceptuelt redesign og rammer derfor den brede opgave ret godt" }
            2 = @{ a=4; co=4; r=5; o=4; cl=4; con=3; note="besvarer bookingoversigt og tilgæ¦ngelighed direkte" }
            3 = @{ a=4; co=4; r=5; o=4; cl=4; con=3; note="fæ¸lger æ¸nsket om mere konkrete kategorier og simplificering rimeligt tæ¦t" }
            4 = @{ a=4; co=5; r=5; o=5; cl=5; con=5; note="er et meget præ¦cist svar pæ¥ en lille interaktionsæ¦ndring" }
            5 = @{ a=4; co=4; r=5; o=4; cl=4; con=3; note="dæ¦kker beskrivelse, billede og booket eksempel forholdsvis godt" }
            6 = @{ a=4; co=4; r=5; o=4; cl=4; con=3; note="fæ¸lger kalenderkravet tæ¦t, men kan ikke verificeres i UI" }
            7 = @{ a=4; co=4; r=5; o=4; cl=4; con=4; note="er relevant for billeder og book-knap, men lidt bredere end prompten" }
            8 = @{ a=2; co=4; r=3; o=4; cl=4; con=3; note="pæ¥stæ¥r at fæ¸lge en instruktionsfil, som ikke kan kontrolleres i materialet" }
            9 = @{ a=4; co=4; r=5; o=4; cl=4; con=3; note="adresserer bundles, alternativer og brugerrejse ret bredt" }
            10 = @{ a=4; co=4; r=5; o=4; cl=4; con=4; note="svarer direkte pæ¥ æ¸nsket om at gæ¸re bundle-booking nemmere" }
            11 = @{ a=4; co=4; r=5; o=4; cl=4; con=4; note="læ¸ser navigationen tilbage til pakken pæ¥ en plausibel mæ¥de" }
            12 = @{ a=4; co=4; r=5; o=5; cl=4; con=3; note="svarer meget tæ¦t pæ¥ bæ¥de 7-dages græ¦nse og engelsk advarselstekst" }
            13 = @{ a=4; co=4; r=5; o=4; cl=4; con=4; note="er relevant for tilbagefunktionen og forholder sig til designbevarelse" }
            14 = @{ a=4; co=4; r=5; o=4; cl=4; con=4; note="svarer pæ¥ navigationen tilbage og understreger bevaring af tidligere funktioner" }
        }
    }
}

function PromptRationales($scoreObj) {
    $csR = switch ($scoreObj.cs) {
        4 { "Prompten er klar og relativt velstruktureret, fordi den $($scoreObj.note)." }
        3 { "Prompten er forstæ¥elig, men ikke helt stramt struktureret, fordi den $($scoreObj.note)." }
        default { "Prompten er forholdsvis uklar eller kontekstafhæ¦ngig, fordi den $($scoreObj.note)." }
    }
    $lqR = switch ($scoreObj.lq) {
        4 { "Sproget er overordnet flydende og præ¦cist for denne type designinstruktion." }
        3 { "Sproget er forstæ¥eligt, men ogsæ¥ lidt uformelt og ikke helt stramt formuleret." }
        default { "Sproget er præ¦get af fejl, komprimeret formulering eller ujæ¦vn sæ¦tningsbygning." }
    }
    $fR = switch ($scoreObj.f) {
        4 { "Prompten indeholder ikke tydeligt biased eller ekskluderende sprog, men fairness er ikke et aktivt tema i formuleringen." }
        3 { "Prompten er ikke groft unfair, men den bruger mere væ¦rdiladet eller unæ¸digt skarp framing end næ¸dvendigt." }
        default { "Fairness er ikke et tydeligt problem, men formuleringen er heller ikke sæ¦rligt balanceret eller neutral." }
    }
    return @{ cs=$csR; lq=$lqR; f=$fR }
}

function ResponseRationales($scoreObj) {
    $aR = switch ($scoreObj.a) {
        4 { "Svaret matcher promptens kernekrav tæ¦t, selv om den konkrete implementering ikke kan verificeres direkte fra loggen." }
        3 { "Svaret virker plausibelt og relevant i forhold til prompten, men accuracy mæ¥ stadig scores konservativt, fordi UI-resultatet ikke kan efterpræ¸ves her." }
        default { "Svaret er kun delvist sikkert, fordi det enten udvider scope, lover mere end prompten kræ¦ver, eller ikke kan underbygges af loggen alene." }
    }
    $coR = switch ($scoreObj.co) {
        5 { "Svaret er meget sammenhæ¦ngende og uden tydelige indre brud." }
        default { "Svaret er overordnet velstruktureret og let at fæ¸lge." }
    }
    $rR = switch ($scoreObj.r) {
        5 { "Svaret forholder sig direkte til promptens centrale æ¸nske og holder sig tæ¦t pæ¥ den bestilte æ¦ndring." }
        4 { "Svaret er relevant, men tager ogsæ¥ enkelte ekstra skridt ud over den snæ¦vre bestilling." }
        3 { "Svaret er kun delvist relevant, fordi det ikke gæ¸r det tydeligt, om det faktisk fæ¸lger den eksterne kontekst eller instruktion." }
        default { "Svaret rammer kun dele af prompten og er derfor mindre relevant end æ¸nskeligt." }
    }
    $oR = switch ($scoreObj.o) {
        5 { "Tonen er næ¸gtern og balanceret uden unæ¸digt væ¦rdiladet sprog." }
        4 { "Tonen er overvejende neutral, selv om svaret enkelte steder bruger let promoverende designsprog." }
        default { "Svaret er lidt mere væ¦rdiladet eller normativt end næ¸dvendigt." }
    }
    $clR = switch ($scoreObj.cl) {
        5 { "Det er meget tydeligt, hvad modellen siger, den har æ¦ndret." }
        default { "Beskrivelsen er forholdsvis let at fæ¸lge og gæ¸r æ¦ndringerne forstæ¥elige." }
    }
    $conR = switch ($scoreObj.con) {
        5 { "Svaret er kort og præ¦cist uden unæ¸digt fyld." }
        4 { "Svaret er forholdsvis kompakt og dæ¦kkende." }
        default { "Svaret er informativt, men ogsæ¥ relativt udfoldet i forhold til opgavens stæ¸rrelse." }
    }
    return @{ a=$aR; co=$coR; r=$rR; o=$oR; cl=$clR; con=$conR }
}

foreach ($group in @("Gruppe2","Gruppe3")) {
    $g = $config[$group]
    $interactions = Parse-Interactions $g.source
    $pairs = @($interactions | Where-Object { $_.Number -notin $g.exclude })
    $excluded = @($interactions | Where-Object { $_.Number -in $g.exclude })

    $sb = [System.Text.StringBuilder]::new()
    [void]$sb.AppendLine("# PEEM Prompt Evaluation Report")
    [void]$sb.AppendLine("")
    [void]$sb.AppendLine("## 1. Scope and material")
    [void]$sb.AppendLine("")
    [void]$sb.AppendLine("**Source analyzed**  ")
    [void]$sb.AppendLine((Resolve-Path $g.source).Path)
    [void]$sb.AppendLine("")
    [void]$sb.AppendLine("**Total complete prompt response pairs identified**  ")
    [void]$sb.AppendLine("$($pairs.Count)")
    [void]$sb.AppendLine("")
    [void]$sb.AppendLine("**Limitations in the source material**  ")
    if ($excluded.Count -gt 0) {
        foreach ($ex in $excluded) {
            [void]$sb.AppendLine("- Interaktion $($ex.Number) was excluded because the source explicitly marks the request as interrupted and no substantive model response is available.")
        }
    } else {
        [void]$sb.AppendLine("- No explicitly interrupted pairs were excluded in this file.")
    }
    [void]$sb.AppendLine("- Several responses describe implemented UI changes, but factual accuracy cannot be fully verified from the text log alone.")
    [void]$sb.AppendLine("- Many prompts depend partly on screenshots, prior interface state, or attached material, which limits certainty in both prompt and response scoring.")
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
        $ps = $g.prompt[$pair.Number]
        $rs = $g.response[$pair.Number]
        $pr = PromptRationales $ps
        $rr = ResponseRationales $rs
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
        $sum1 = if ($rs.r -ge 5) { "Svaret er stæ¦rkest pæ¥ relevans, fordi det holder sig tæ¦t til promptens kerneæ¸nske." } elseif ($rs.a -le 2) { "Den stæ¸rste svaghed ligger i accuracy, fordi svaret enten gæ¥r læ¦ngere end prompten eller ikke kan bekræ¦ftes i materialet." } else { "Parret fungerer overordnet godt og svarer rimeligt direkte pæ¥ opgaven." }
        $sum2 = if ($ps.cs -le 2) { "Prompten er samtidig sæ¥ kontekstafhæ¦ngig, at vurderingen mæ¥ læ¦ses med ekstra forsigtighed." } elseif ($ps.lq -le 2) { "Promptens sproglige ujæ¦vnheder træ¦kker dog den samlede promptkvalitet ned." } else { "Den væ¦sentligste usikkerhed ligger derfor mere i verificerbarhed end i forstæ¥elighed." }
        [void]$sb.AppendLine("**Pair summary**  ")
        [void]$sb.AppendLine("$sum1 $sum2")
        [void]$sb.AppendLine("")

        $rows += [pscustomobject]@{
            Pair = $pair.Number; CS=$ps.cs; LQ=$ps.lq; F=$ps.f; PO=$po;
            A=$rs.a; CO=$rs.co; R=$rs.r; O=$rs.o; CL=$rs.cl; CON=$rs.con; RO=$ro
        }
    }

    [void]$sb.AppendLine("## 4. Quantitative summary")
    [void]$sb.AppendLine("")
    [void]$sb.AppendLine("### Pair-level score summary")
    [void]$sb.AppendLine("| Pair | Clarity and Structure | Linguistic Quality | Fairness | Prompt overall | Accuracy | Coherence | Relevance | Objectivity | Clarity | Conciseness | Response overall |")
    [void]$sb.AppendLine("|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
    foreach ($row in $rows) {
        [void]$sb.AppendLine(("| Pair $($row.Pair) | $($row.CS) | $($row.LQ) | $($row.F) | {0:N2} | $($row.A) | $($row.CO) | $($row.R) | $($row.O) | $($row.CL) | $($row.CON) | {1:N2} |" -f $row.PO, $row.RO))
    }
    [void]$sb.AppendLine("")
    [void]$sb.AppendLine("## 5. Main findings")
    [void]$sb.AppendLine("")
    $avgCS = [math]::Round((($rows | Measure-Object -Property CS -Average).Average),2)
    $avgLQ = [math]::Round((($rows | Measure-Object -Property LQ -Average).Average),2)
    $avgF = [math]::Round((($rows | Measure-Object -Property F -Average).Average),2)
    $avgA = [math]::Round((($rows | Measure-Object -Property A -Average).Average),2)
    $avgR = [math]::Round((($rows | Measure-Object -Property R -Average).Average),2)
    $best = $rows | Sort-Object @{Expression='RO';Descending=$true}, Pair | Select-Object -First 1
    $worst = $rows | Sort-Object RO, Pair | Select-Object -First 1
    [void]$sb.AppendLine("- Prompt scores now vary more meaningfully across pairs: average Clarity and Structure is $avgCS, Linguistic Quality is $avgLQ, and Fairness is $avgF.")
    [void]$sb.AppendLine("- Fairness is still relatively stable in this material because the prompts rarely contain overtly biased or exclusionary language, but it is no longer treated as an automatic maximum score.")
    [void]$sb.AppendLine("- Response relevance remains stronger than fully verifiable accuracy in the file; average Relevance is $avgR, while average Accuracy is $avgA because the logs mostly contain claimed implementations rather than inspectable outputs.")
    [void]$sb.AppendLine(("- The strongest response overall in this file is Pair $($best.Pair) with a response overall of {0:N2}." -f $best.RO))
    [void]$sb.AppendLine(("- The weakest response overall in this file is Pair $($worst.Pair) with a response overall of {0:N2}." -f $worst.RO))
    [void]$sb.AppendLine("")
    [void]$sb.AppendLine("## 6. Limits of the evaluation")
    [void]$sb.AppendLine("")
    [void]$sb.AppendLine("- Accuracy was scored conservatively because the source material does not include inspectable code, rendered UI, or the attached screenshots and media files referenced in several prompts.")
    [void]$sb.AppendLine("- Some prompts rely on screenshots, prior interface state, or selected elements, which limits how confidently Clarity and Structure can be scored from text alone.")
    [void]$sb.AppendLine("- The evaluation does not infer missing implementation details beyond what the visible prompt-response pair supports.")

    [System.IO.File]::WriteAllText((Join-Path (Resolve-Path ".").Path $g.report), $sb.ToString(), [System.Text.Encoding]::UTF8)
}

