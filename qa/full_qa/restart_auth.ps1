# Restarts only the QA auth-service (port 13001) so its in-memory rate limiters reset between test groups.
$root = (Resolve-Path "$PSScriptRoot\..\..").Path
$be = Join-Path $root 'backend'
$pidFile = Join-Path $PSScriptRoot '.auth_qa.pid'
# Kill the whole previous QA tree (cmd -> npm -> nodemon -> ts-node) so no orphan nodemon processes pile up.
if (Test-Path $pidFile) { $old = [int](Get-Content $pidFile); taskkill /PID $old /T /F 2>$null | Out-Null }
$c = Get-NetTCPConnection -LocalPort 13001 -State Listen -ErrorAction SilentlyContinue | Select -First 1
if ($c) { taskkill /PID $c.OwningProcess /T /F 2>$null | Out-Null }
Start-Sleep 2
# SAFETY: the restarted auth-service must use the QA database, never the dev one (an earlier version leaked test users into dev).
$qa = $env:QA_DB_URL
if (-not $qa -or -not (($qa -split '\?')[0]).EndsWith('/jobportal_qa')) { 'REFUSING: QA_DB_URL must point at jobportal_qa'; exit 2 }
$env:DATABASE_URL = $qa
$env:INTERNAL_SERVICE_KEY = 'qa-internal-key-0123456789-abcdefghijklmnop'
$env:NOTIFICATION_SERVICE_URL = 'http://localhost:1'
$env:ALLOWED_ORIGINS = 'http://localhost:3000'
$env:PORT = '13001'
$proc = Start-Process cmd.exe -ArgumentList '/c', 'npm run dev' -WorkingDirectory (Join-Path $be 'auth-service') -WindowStyle Hidden -PassThru
$proc.Id | Set-Content $pidFile
for ($i = 0; $i -lt 45; $i++) { try { Invoke-WebRequest -UseBasicParsing http://localhost:13001/health -TimeoutSec 2 | Out-Null; 'auth up'; exit 0 } catch { Start-Sleep 1 } }
'auth NOT up'; exit 1
