# Restarts only the QA job-service (port 13002) so its in-memory write limiter (120 writes / 15 min / IP) resets between test groups. QA database only.
$root = (Resolve-Path "$PSScriptRoot\..\..").Path
$be = Join-Path $root 'backend'
$qa = $env:QA_DB_URL
if (-not $qa -or -not (($qa -split '\?')[0]).EndsWith('/jobportal_qa')) { 'REFUSING: QA_DB_URL must point at jobportal_qa'; exit 2 }
$pidFile = Join-Path $PSScriptRoot '.job_qa.pid'
if (Test-Path $pidFile) { $old = [int](Get-Content $pidFile); taskkill /PID $old /T /F 2>$null | Out-Null }
$c = Get-NetTCPConnection -LocalPort 13002 -State Listen -ErrorAction SilentlyContinue | Select -First 1
if ($c) { taskkill /PID $c.OwningProcess /T /F 2>$null | Out-Null }
Start-Sleep 2
$env:DATABASE_URL = $qa
$env:INTERNAL_SERVICE_KEY = 'qa-internal-key-0123456789-abcdefghijklmnop'
$env:NOTIFICATION_SERVICE_URL = 'http://localhost:1'
$env:AUTH_SERVICE_URL = 'http://localhost:13001'
$env:ALLOWED_ORIGINS = 'http://localhost:3000'
$env:PORT = '13002'
$proc = Start-Process cmd.exe -ArgumentList '/c', 'npm run dev' -WorkingDirectory (Join-Path $be 'job-service') -WindowStyle Hidden -PassThru
$proc.Id | Set-Content $pidFile
for ($i = 0; $i -lt 45; $i++) { try { Invoke-WebRequest -UseBasicParsing http://localhost:13002/api/v1/jobs -TimeoutSec 2 | Out-Null; 'job up'; exit 0 } catch { Start-Sleep 1 } }
'job NOT up'; exit 1
