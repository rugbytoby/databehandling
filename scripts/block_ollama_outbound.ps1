param(
    [string]$OllamaExe = "C:\Users\tobya\AppData\Local\Programs\Ollama\ollama.exe",
    [string]$RuleName = "Block Ollama Outbound"
)

$ErrorActionPreference = "Stop"

if (-not (Test-Path -LiteralPath $OllamaExe)) {
    throw "Could not find ollama.exe at $OllamaExe"
}

$existing = Get-NetFirewallRule -DisplayName $RuleName -ErrorAction SilentlyContinue
if (-not $existing) {
    New-NetFirewallRule `
        -DisplayName $RuleName `
        -Direction Outbound `
        -Program $OllamaExe `
        -Action Block `
        -Profile Any | Out-Null
}

Get-NetFirewallRule -DisplayName $RuleName | Select-Object DisplayName, Enabled, Direction, Action
