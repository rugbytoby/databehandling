param(
    [string]$Model = "qwen2.5:3b",
    [string]$InputPath = "rensede_interaktioner",
    [string]$OutputDir = "reports/peem_prompt_evaluation_reports",
    [double]$Temperature = 0.1,
    [int]$NumPredict = 420,
    [int]$NumCtx = 2048,
    [string]$KeepAlive = "30m",
    [ValidateSet("auto", "all", "first_last")]
    [string]$Scope = "auto",
    [int]$MaxPairs = 0,
    [switch]$Fast,
    [switch]$DryRun
)

$scriptPath = Join-Path $PSScriptRoot "analyze_peem_with_ollama.py"

if ($Fast) {
    if ($PSBoundParameters.ContainsKey("Model") -eq $false) {
        $Model = "qwen2.5:3b"
    }
    if ($PSBoundParameters.ContainsKey("NumPredict") -eq $false) {
        $NumPredict = 260
    }
    if ($PSBoundParameters.ContainsKey("Scope") -eq $false) {
        $Scope = "first_last"
    }
    if ($PSBoundParameters.ContainsKey("MaxPairs") -eq $false) {
        $MaxPairs = 6
    }
    if ($PSBoundParameters.ContainsKey("NumCtx") -eq $false) {
        $NumCtx = 2048
    }
}

$args = @(
    $scriptPath,
    "--model", $Model,
    "--input", $InputPath,
    "--output-dir", $OutputDir,
    "--temperature", $Temperature,
    "--num-predict", $NumPredict,
    "--num-ctx", $NumCtx,
    "--keep-alive", $KeepAlive,
    "--scope", $Scope
)

if ($MaxPairs -gt 0) {
    $args += @("--max-pairs", $MaxPairs)
}

if ($DryRun) {
    $args += "--dry-run"
}

python $args
