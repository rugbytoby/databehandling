param(
    [string]$OllamaExe = "C:\Users\tobya\AppData\Local\Programs\Ollama\ollama.exe",
    [int]$Port = 11434
)

$ErrorActionPreference = "Stop"

$results = [ordered]@{}

$results["timestamp"] = (Get-Date).ToString("s")
$results["ollama_exe_exists"] = Test-Path -LiteralPath $OllamaExe

$commandInfo = Get-Command ollama -ErrorAction SilentlyContinue
$results["ollama_command_path"] = if ($commandInfo) { $commandInfo.Source } else { $null }

$listenerLines = netstat -ano | Select-String ":$Port"
$results["netstat_port_lines"] = @($listenerLines | ForEach-Object { $_.ToString().Trim() })
$results["localhost_only"] = -not (@($results["netstat_port_lines"]) | Where-Object { $_ -match "0\.0\.0\.0:$Port|:$Port\s+\[::\]" })

$fwRules = Get-NetFirewallApplicationFilter -Program $OllamaExe -ErrorAction SilentlyContinue |
    Get-NetFirewallRule -ErrorAction SilentlyContinue |
    Select-Object DisplayName, Enabled, Direction, Action
$results["firewall_rules"] = @($fwRules)
$results["has_outbound_block_rule"] = @($fwRules | Where-Object { $_.Direction -eq "Outbound" -and $_.Action -eq "Block" -and $_.Enabled -eq "True" }).Count -gt 0

$ollamaProcesses = Get-Process ollama -ErrorAction SilentlyContinue | Select-Object Id, ProcessName, StartTime
$results["ollama_processes"] = @($ollamaProcesses)

$modelList = ollama list
$results["ollama_models_raw"] = @($modelList)

$results | ConvertTo-Json -Depth 5
