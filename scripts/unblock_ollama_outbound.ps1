param(
    [string]$RuleName = "Block Ollama Outbound"
)

$ErrorActionPreference = "Stop"

$existing = Get-NetFirewallRule -DisplayName $RuleName -ErrorAction SilentlyContinue
if ($existing) {
    Remove-NetFirewallRule -DisplayName $RuleName
}

Write-Output "Removed firewall rule: $RuleName"
