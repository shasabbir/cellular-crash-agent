$ErrorActionPreference = 'Stop'
$record = Join-Path (Get-Location) 'runs/final-campaign/ops'
$serverExe = (Resolve-Path .work/llm/runtime/llama-server.exe).Path
$models = (Resolve-Path .work/llm/models).Path
$running = Get-NetTCPConnection -LocalPort 8089 -State Listen -ErrorAction SilentlyContinue
if ($running) {
    throw "Port 8089 already has a listener (PID $($running.OwningProcess)); preserve the existing service."
}
$serverArgs = @('--models-dir', $models, '--models-max', '1', '--host', '127.0.0.1', '--port', '8089',
                '-c', '4096', '-ngl', '999', '-np', '1', '--reasoning', 'off', '--jinja')
$launch = @{FilePath = $serverExe; ArgumentList = $serverArgs; WindowStyle = 'Hidden'; PassThru = $true;
            RedirectStandardOutput = (Join-Path $record 'pre-main-llm-server-stdout.log');
            RedirectStandardError = (Join-Path $record 'pre-main-llm-server-stderr.log')}
$server = Start-Process @launch
$info = [pscustomobject]@{pid = $server.Id; executable = $serverExe; argv = $serverArgs;
                         executable_sha256 = (Get-FileHash -LiteralPath $serverExe -Algorithm SHA256).Hash.ToLowerInvariant();
                         started_utc = [DateTime]::UtcNow.ToString('o')}
$info | ConvertTo-Json -Depth 5 | Set-Content (Join-Path $record 'pre-main-llm-server-launch.json') -Encoding utf8
for ($attempt = 0; $attempt -lt 40; $attempt++) {
    if ($server.HasExited) {
        throw "The local model router exited before becoming ready. See the saved server logs."
    }
    try {
        $health = Invoke-RestMethod http://127.0.0.1:8089/health -TimeoutSec 2
        if ($health.status -eq 'ok') {
            Invoke-RestMethod http://127.0.0.1:8089/v1/models -TimeoutSec 2 |
                ConvertTo-Json -Depth 12 | Set-Content (Join-Path $record 'pre-main-llm-models.json') -Encoding utf8
            Write-Output "Local model router ready (PID $($server.Id))."
            exit 0
        }
    } catch {
        Start-Sleep -Milliseconds 500
    }
}
throw "The local model router did not report ready. See the saved server logs."

