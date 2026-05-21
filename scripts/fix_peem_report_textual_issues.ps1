Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

function Replace-InFile {
    param(
        [string]$Path,
        [hashtable]$Replacements
    )
    $content = Get-Content -Path $Path -Raw
    foreach ($key in $Replacements.Keys) {
        $content = $content.Replace($key, $Replacements[$key])
    }
    Set-Content -Path $Path -Value $content -Encoding UTF8
}

$group1 = "reports/peem_prompt_evaluation_reports/Gruppe1_interaktioner_renset_peem_report.md"
$group4 = "reports/peem_prompt_evaluation_reports/Gruppe4_interaktioner_renset_peem_report.md"

Replace-InFile -Path $group1 -Replacements @{
    "contains embedded editor/tool text" = "indeholder indlejret værktøjstekst";
    "depends partly on attached visual context" = "afhænger delvist af vedhæftet visuel kontekst";
    "bundles several design requests into one instruction" = "samler flere designønsker i én instruktion";
    "is a short direct design instruction" = "er en kort og direkte designinstruktion";
    "## 6. Limits" = "## 6. Limits of the evaluation";
    "| Objectivity | 3 | Svaret er mere vaerdiladet eller normativt end noedvendigt for opgaven. |" = "| Objectivity | 3 | Det tomme svar bruger ikke ladet sprog, men objektivitetskriteriet kan kun vurderes meget begrænset, fordi der reelt ikke er et svar. |";
    "| Clarity | 1 | Det er kun delvist tydeligt, hvad der faktisk er blevet gjort. |" = "| Clarity | 1 | Det er ikke tydeligt, hvad der er blevet gjort, fordi svaret er tomt. |";
    "| Conciseness | 1 | Svaret er enten for tyndt eller for lidt udfoldet til opgaven. |" = "| Conciseness | 1 | Svaret er så underudfoldet, at det ikke giver den nødvendige information til opgaven. |";
    "| Coherence | 1 | Svaret er kun delvist udfoldet som en sammenhaengende respons. |" = "| Coherence | 1 | Der er reelt ingen sammenhængende respons at vurdere, fordi svaret er tomt. |"
}

Replace-InFile -Path $group4 -Replacements @{
    "| Fairness | 5 | Prompten er ikke groft unfair, men den bruger mere væ¦rdiladet eller unæ¸digt skarp framing end næ¸dvendigt. |" = "| Fairness | 5 | Prompten er neutralt formuleret uden tydeligt biased, ekskluderende eller unødigt ladet sprog. |"
}
