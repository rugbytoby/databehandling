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

$config = @{
  "Gruppe4" = @{
    source="rensede_interaktioner/Gruppe4_interaktioner_renset.txt"
    report="reports/peem_prompt_evaluation_reports/Gruppe4_interaktioner_renset_peem_report.md"
    exclude=@()
    prompt=@{
      1=@{cs=5;lq=4;f=5;note="lang og detaljeret, men velordnet med klart designscope"}
      2=@{cs=4;lq=3;f=5;note="kort og tydeligt om AAU-header og branding"}
      3=@{cs=3;lq=2;f=4;note="er afhængig af et screenshot og har tydelige sproglige fejl"}
      4=@{cs=4;lq=2;f=5;note="er konkret om hero-ændringer, men indeholder værktøjsstøj"}
      5=@{cs=3;lq=2;f=4;note="er kort, men afhænger af visuel kontekst og værktøjsmetadata"}
      6=@{cs=2;lq=2;f=4;note="blander redigeringsstøj med selve ønsket og er derfor strukturelt svagere"}
    }
    response=@{
      1=@{a=3;co=4;r=5;o=4;cl=4;con=3;note="dækker de fleste bestilte elementer, men kan ikke verificeres direkte"}
      2=@{a=3;co=4;r=5;o=4;cl=4;con=3;note="rammer brandjusteringen rimeligt tæt, men er stadig selvrapporteret"}
      3=@{a=3;co=4;r=5;o=4;cl=4;con=3;note="svarer relevant på header og sprogskift, men uden verificerbar evidens"}
      4=@{a=4;co=4;r=5;o=4;cl=4;con=4;note="er en forholdsvis præcis respons på en afgrænset hero-opgave"}
      5=@{a=4;co=5;r=5;o=4;cl=5;con=5;note="matcher den lille style-opgave meget tæt og klart"}
      6=@{a=3;co=4;r=5;o=4;cl=4;con=3;note="løser popup-assistenten plausibelt, men bygger på flere tekniske antagelser"}
    }
  }
  "Gruppe5" = @{
    source="rensede_interaktioner/Gruppe5_interaktioner_renset.txt"
    report="reports/peem_prompt_evaluation_reports/Gruppe5_interaktioner_renset_peem_report.md"
    exclude=@()
    prompt=@{
      1=@{cs=4;lq=3;f=4;note="forklarer layout og kliksti relativt tydeligt"}
      2=@{cs=3;lq=2;f=4;note="er kort, men afhænger af et vedhæftet billede og et stilreferencepunkt"}
      3=@{cs=4;lq=3;f=4;note="samler forside, underside og søgelogik ret klart"}
      4=@{cs=3;lq=2;f=4;note="er afhængig af vedhæftet materiale og værktøjsstøj"}
      5=@{cs=4;lq=2;f=3;note="er klart korrigerende, men også skarpere og mere værdiladet i tonen"}
      6=@{cs=4;lq=3;f=4;note="er en tydelig kursændring væk fra video"}
      7=@{cs=3;lq=3;f=4;note="er kort og forståelig, men afhænger af et billede"}
      8=@{cs=3;lq=3;f=4;note="er en enkel rollback-instruktion"}
      9=@{cs=4;lq=3;f=4;note="beskriver animation og popup-adfærd ret tydeligt"}
      10=@{cs=4;lq=3;f=4;note="er konkret om hel chat og gemning under profil"}
      11=@{cs=4;lq=3;f=4;note="er meget tydelig om ønsket gemmefunktion"}
      12=@{cs=3;lq=2;f=4;note="gentager en tidligere baggrundsanmodning og er stærkt visuelt afhængig"}
      13=@{cs=4;lq=3;f=4;note="er klart om kamera-side og søgning"}
      14=@{cs=3;lq=2;f=4;note="er en visuel baggrundsanmodning med værktøjsstøj"}
      15=@{cs=4;lq=2;f=3;note="er tydelig som kritik, men værdiladet og mindre neutral"}
      16=@{cs=4;lq=3;f=4;note="er enkel og tydelig om at droppe video"}
      17=@{cs=3;lq=3;f=4;note="er kort og billedafhængig"}
      18=@{cs=3;lq=3;f=4;note="er en kort rollback-instruktion"}
      19=@{cs=4;lq=3;f=4;note="beskriver Ask AI-interaktion og popup klart"}
      20=@{cs=4;lq=3;f=4;note="er tydelig om fuld chat og gemning"}
      21=@{cs=4;lq=3;f=4;note="gentager gemmekravet mere snævert og klart"}
      22=@{cs=4;lq=3;f=4;note="er tydelig om problem i åben chat og behov for hjælp"}
      23=@{cs=3;lq=3;f=4;note="er kort, men kræver kendskab til menubarens visuelle overlap"}
    }
    response=@{
      1=@{a=4;co=4;r=5;o=4;cl=4;con=3;note="svarer direkte på den interaktive hjemmeside og order history"}
      2=@{a=3;co=4;r=4;o=4;cl=4;con=3;note="er relevant om baggrundsoplevelse, men mere generel end prompten"}
      3=@{a=4;co=4;r=5;o=4;cl=4;con=3;note="rammer kamera-undersiden og behovsopdeling godt"}
      4=@{a=3;co=4;r=5;o=4;cl=4;con=4;note="besvarer den konkrete videobaggrund plausibelt"}
      5=@{a=3;co=4;r=4;o=4;cl=4;con=3;note="svarer på kritikken, men kan stadig ikke verificeres"}
      6=@{a=4;co=4;r=5;o=5;cl=4;con=4;note="er meget tæt på den enkle anmodning om at droppe video"}
      7=@{a=3;co=4;r=5;o=4;cl=4;con=4;note="løser billedudskiftningen plausibelt"}
      8=@{a=4;co=5;r=5;o=5;cl=5;con=5;note="er en præcis rollback-respons på en lille ændring"}
      9=@{a=3;co=4;r=5;o=3;cl=4;con=3;note="er relevant, men bygger på uverificerbar Gemini-integration"}
      10=@{a=4;co=4;r=5;o=4;cl=4;con=3;note="løser det ønskede chat-flow ret klart"}
      11=@{a=1;co=3;r=1;o=4;cl=4;con=4;note="er klart off-topic og genbruger et tidligere svar"}
      12=@{a=2;co=3;r=2;o=4;cl=4;con=3;note="svarer mere som en generel baggrundsbeskrivelse end på den aktuelle kontekst"}
      13=@{a=4;co=4;r=5;o=4;cl=4;con=3;note="rammer kamera-undersiden og søgelogikken godt"}
      14=@{a=3;co=4;r=5;o=4;cl=4;con=4;note="besvarer videobaggrunden plausibelt"}
      15=@{a=3;co=4;r=4;o=4;cl=4;con=3;note="er en forbedringspåstand, men stadig kun indirekte verificerbar"}
      16=@{a=4;co=4;r=5;o=5;cl=4;con=4;note="følger den enkle kursændring meget tæt"}
      17=@{a=3;co=4;r=5;o=4;cl=4;con=4;note="løser billedudskiftningen plausibelt"}
      18=@{a=4;co=5;r=5;o=5;cl=5;con=5;note="er en meget præcis rollback-respons"}
      19=@{a=3;co=4;r=5;o=3;cl=4;con=3;note="er relevant, men hviler på uverificerbar AI-funktionalitet"}
      20=@{a=4;co=4;r=5;o=4;cl=4;con=3;note="løser det ønskede chat-flow ret klart"}
      21=@{a=4;co=4;r=5;o=4;cl=4;con=4;note="er direkte relevant for gemmefunktionen under profil"}
      22=@{a=4;co=4;r=5;o=4;cl=4;con=4;note="adresserer problemet med at gemme i åben chat konkret"}
      23=@{a=4;co=4;r=5;o=4;cl=4;con=4;note="løser overlap-problemet med menubar og gem-knap relativt præcist"}
    }
  }
  "Gruppe6" = @{
    source="rensede_interaktioner/Gruppe6_interaktioner_renset.txt"
    report="reports/peem_prompt_evaluation_reports/Gruppe6_interaktioner_renset_peem_report.md"
    exclude=@(3,4)
    prompt=@{
      1=@{cs=4;lq=2;f=4;note="har et klart overordnet mål, men er lang og sprogligt ujævn"}
      2=@{cs=4;lq=3;f=4;note="er tydelig om søgning og AI-assistent med eksempler"}
      5=@{cs=4;lq=3;f=4;note="er klar om et mere playful bookingsystem"}
      6=@{cs=4;lq=2;f=3;note="er tydelig, men skrevet i meget ladet versal-form og med tematisk framing"}
      7=@{cs=2;lq=3;f=4;note="er afhængig af en uploadet instruktionsfil og dermed mindre selvstændig"}
      8=@{cs=3;lq=3;f=4;note="er kort og klar, men ret minimal"}
      9=@{cs=3;lq=2;f=4;note="er forståelig, men sprogligt ujævn og kort"}
      10=@{cs=4;lq=3;f=4;note="er tydelig om at gøre overskrift og søgefelt større"}
      11=@{cs=4;lq=2;f=3;note="er klar, men meget følelsesladet med dobbelt udråbstegn"}
      12=@{cs=4;lq=2;f=4;note="er funktionelt tydelig, men har stavefejl og lidt ru formulering"}
      13=@{cs=3;lq=2;f=4;note="er kort og noget sprogligt ujævn"}
      14=@{cs=4;lq=3;f=4;note="er tydelig om mine missioner og aktive versus tidligere lån"}
      15=@{cs=4;lq=3;f=4;note="er et klart mikroprompt om se detaljer"}
      16=@{cs=4;lq=3;f=4;note="er en enkel og tydelig funktionsudvidelse"}
      17=@{cs=4;lq=3;f=4;note="er kort, men klart om at aktivere søgebjælken"}
      18=@{cs=4;lq=3;f=4;note="er tydelig om at gøre søgning mere intuitiv"}
    }
    response=@{
      1=@{a=1;co=2;r=2;o=4;cl=1;con=2;note="er reelt kun en påbegyndt statuslinje og ikke en egentlig respons"}
      2=@{a=4;co=4;r=5;o=4;cl=4;con=3;note="løser søgning og AI-eksempler relativt bredt og relevant"}
      5=@{a=3;co=4;r=5;o=3;cl=4;con=3;note="rammer playful-temaet, men går meget langt i sin egen metafor"}
      6=@{a=3;co=4;r=5;o=3;cl=4;con=3;note="følger mission/Bond-sporet, men bliver også mere tematisk end neutralt"}
      7=@{a=2;co=4;r=3;o=3;cl=4;con=3;note="påstår at følge systeminstruktioner, som ikke kan verificeres i materialet"}
      8=@{a=4;co=4;r=5;o=3;cl=4;con=4;note="løser audio-underkategorier klart, men med tematisk tone"}
      9=@{a=4;co=4;r=5;o=3;cl=4;con=4;note="følger ønsket om andre kategorier relativt præcist"}
      10=@{a=4;co=4;r=5;o=4;cl=4;con=4;note="svarer klart på overskriftskassens størrelse"}
      11=@{a=4;co=5;r=5;o=5;cl=5;con=5;note="er meget tæt og præcis på den lille typografiske rettelse"}
      12=@{a=4;co=4;r=5;o=4;cl=4;con=3;note="løser tutorial-ønsket bredt og konkret"}
      13=@{a=5;co=5;r=5;o=5;cl=5;con=5;note="er et meget præcist svar på en lille bundle-ændring"}
      14=@{a=4;co=4;r=5;o=3;cl=4;con=3;note="løser mine missioner, men med ret stærk agent-tematik"}
      15=@{a=4;co=4;r=5;o=3;cl=4;con=4;note="er direkte relevant for se detaljer-funktionen"}
      16=@{a=4;co=4;r=5;o=4;cl=4;con=4;note="følger ønsket om faktisk download relativt præcist"}
      17=@{a=3;co=4;r=5;o=3;cl=4;con=4;note="aktiverer søgebjælken plausibelt, men bygger delvist på AI-antagelser"}
      18=@{a=4;co=4;r=5;o=4;cl=4;con=4;note="løser intuitiv søgning med konkrete interfacegreb"}
    }
  }
}

function PromptR($s) {
  @{
    cs = if($s.cs -ge 4){"Prompten er klar og relativt velstruktureret, fordi den $($s.note)."} elseif($s.cs -eq 3){"Prompten er forståelig, men ikke helt stramt struktureret, fordi den $($s.note)."} else {"Prompten er forholdsvis uklar eller kontekstafhængig, fordi den $($s.note)."}
    lq = if($s.lq -ge 4){"Sproget er overordnet flydende og præcist for denne type designinstruktion."} elseif($s.lq -eq 3){"Sproget er forståeligt, men også lidt uformelt og ikke helt stramt formuleret."} else {"Sproget er præget af fejl, komprimeret formulering eller ujævn sætningsbygning."}
    f = if($s.f -eq 4){"Prompten indeholder ikke tydeligt biased eller ekskluderende sprog, men fairness er ikke et aktivt tema i formuleringen."} else {"Prompten er ikke groft unfair, men den bruger mere værdiladet eller unødigt skarp framing end nødvendigt."}
  }
}
function RespR($s){
  @{
    a = if($s.a -ge 4){"Svaret matcher promptens kernekrav tæt, selv om den konkrete implementering ikke kan verificeres direkte fra loggen."} elseif($s.a -eq 3){"Svaret virker plausibelt og relevant i forhold til prompten, men accuracy må stadig scores konservativt, fordi UI-resultatet ikke kan efterprøves her."} elseif($s.a -eq 2){"Svaret er kun delvist sikkert, fordi det enten udvider scope, lover mere end prompten kræver, eller ikke kan underbygges af loggen alene."} else {"Svaret leverer ikke en egentlig løsning på prompten."}
    co = if($s.co -eq 5){"Svaret er meget sammenhængende og uden tydelige indre brud."} elseif($s.co -eq 4){"Svaret er overordnet velstruktureret og let at følge."} else {"Svaret er kun delvist udfoldet som en sammenhængende respons."}
    r = if($s.r -eq 5){"Svaret forholder sig direkte til promptens centrale ønske og holder sig tæt på den bestilte ændring."} elseif($s.r -eq 4){"Svaret er relevant, men tager også enkelte ekstra skridt ud over den snævre bestilling."} elseif($s.r -eq 3){"Svaret er kun delvist relevant, fordi det ikke tydeligt viser, om det faktisk følger den eksterne kontekst eller instruktion."} elseif($s.r -eq 2){"Svaret rammer kun dele af prompten og er derfor mindre relevant end ønskeligt."} else {"Svaret er i praksis off-topic i forhold til prompten."}
    o = if($s.o -ge 5){"Tonen er nøgtern og balanceret uden unødigt værdiladet sprog."} elseif($s.o -eq 4){"Tonen er overvejende neutral, selv om svaret enkelte steder bruger let promoverende designsprog."} else {"Svaret er mere tematisk eller værdiladet end nødvendigt for opgaven."}
    cl = if($s.cl -eq 5){"Det er meget tydeligt, hvad modellen siger, den har ændret."} else {"Beskrivelsen er forholdsvis let at følge og gør ændringerne forståelige."}
    con = if($s.con -eq 5){"Svaret er kort og præcist uden unødigt fyld."} elseif($s.con -eq 4){"Svaret er forholdsvis kompakt og dækkende."} else {"Svaret er informativt, men også relativt udfoldet i forhold til opgavens størrelse."}
  }
}

foreach($group in @("Gruppe4","Gruppe5","Gruppe6")){
  $g=$config[$group]
  $interactions=Parse-Interactions $g.source
  $pairs=@($interactions | Where-Object { $_.Number -notin $g.exclude })
  $excluded=@($interactions | Where-Object { $_.Number -in $g.exclude })
  $sb=[System.Text.StringBuilder]::new()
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
  if($excluded.Count -gt 0){ foreach($ex in $excluded){ [void]$sb.AppendLine("- Interaktion $($ex.Number) was excluded because the source explicitly marks the request as interrupted and no substantive model response is available.") } } else { [void]$sb.AppendLine("- No explicitly interrupted pairs were excluded in this file.") }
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
  $rows=@()
  foreach($pair in $pairs){
    $ps=$g.prompt[$pair.Number]; $rs=$g.response[$pair.Number]
    $pr=PromptR $ps; $rr=RespR $rs
    $po=Avg3 $ps.cs $ps.lq $ps.f; $ro=Avg6 @($rs.a,$rs.co,$rs.r,$rs.o,$rs.cl,$rs.con)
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
    $sum1 = if($rs.r -ge 5){"Svaret er stærkest på relevans, fordi det holder sig tæt til promptens kerneønske."} elseif($rs.a -le 2){"Den største svaghed ligger i accuracy, fordi svaret enten ikke leverer nok eller ikke kan bekræftes i materialet."} else {"Parret fungerer overordnet godt og svarer rimeligt direkte på opgaven."}
    $sum2 = if($ps.cs -le 2){"Prompten er samtidig så kontekstafhængig, at vurderingen må læses med ekstra forsigtighed."} elseif($ps.lq -le 2){"Promptens sproglige ujævnheder trækker dog den samlede promptkvalitet ned."} else {"Den væsentligste usikkerhed ligger derfor mere i verificerbarhed end i forståelighed."}
    [void]$sb.AppendLine("**Pair summary**  ")
    [void]$sb.AppendLine("$sum1 $sum2")
    [void]$sb.AppendLine("")
    $rows += [pscustomobject]@{Pair=$pair.Number;CS=$ps.cs;LQ=$ps.lq;F=$ps.f;PO=$po;A=$rs.a;CO=$rs.co;R=$rs.r;O=$rs.o;CL=$rs.cl;CON=$rs.con;RO=$ro}
  }
  [void]$sb.AppendLine("## 4. Quantitative summary")
  [void]$sb.AppendLine("")
  [void]$sb.AppendLine("### Pair-level score summary")
  [void]$sb.AppendLine("| Pair | Clarity and Structure | Linguistic Quality | Fairness | Prompt overall | Accuracy | Coherence | Relevance | Objectivity | Clarity | Conciseness | Response overall |")
  [void]$sb.AppendLine("|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
  foreach($row in $rows){ [void]$sb.AppendLine(("| Pair $($row.Pair) | $($row.CS) | $($row.LQ) | $($row.F) | {0:N2} | $($row.A) | $($row.CO) | $($row.R) | $($row.O) | $($row.CL) | $($row.CON) | {1:N2} |" -f $row.PO,$row.RO)) }
  [void]$sb.AppendLine("")
  [void]$sb.AppendLine("## 5. Main findings")
  [void]$sb.AppendLine("")
  $avgCS=[math]::Round((($rows | Measure-Object -Property CS -Average).Average),2)
  $avgLQ=[math]::Round((($rows | Measure-Object -Property LQ -Average).Average),2)
  $avgF=[math]::Round((($rows | Measure-Object -Property F -Average).Average),2)
  $avgA=[math]::Round((($rows | Measure-Object -Property A -Average).Average),2)
  $avgR=[math]::Round((($rows | Measure-Object -Property R -Average).Average),2)
  $best=$rows | Sort-Object @{Expression='RO';Descending=$true}, Pair | Select-Object -First 1
  $worst=$rows | Sort-Object RO, Pair | Select-Object -First 1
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
  [System.IO.File]::WriteAllText((Join-Path (Resolve-Path ".").Path $g.report),$sb.ToString(),[System.Text.Encoding]::UTF8)
}
