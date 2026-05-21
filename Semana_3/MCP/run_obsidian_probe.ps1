param(
    [string]$Transport = $env:OBSIDIAN_MCP_TRANSPORT,
    [string]$Url = $env:OBSIDIAN_MCP_URL,
    [string]$Command = $env:OBSIDIAN_MCP_COMMAND,
    [string]$VaultPath = $env:OBSIDIAN_VAULT_PATH,
    [int]$Timeout = 10,
    [double]$StartupWait = 1.5
)

if ([string]::IsNullOrWhiteSpace($Transport)) {
    $Transport = "sse"
}

$scriptPath = Join-Path $PSScriptRoot "mcp_probe.py"

if ($Transport -eq "sse") {
    python $scriptPath obsidian --transport sse --url $Url --vault-path $VaultPath --timeout $Timeout
    exit $LASTEXITCODE
}

python $scriptPath obsidian --transport stdio --command $Command --vault-path $VaultPath --startup-wait $StartupWait
exit $LASTEXITCODE

