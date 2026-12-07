# Isolated QA stack: separate database (jobportal_qa) and separate ports, so tests never touch dev data.
#   .\qa\e2e\stack.ps1 up      create DB, push schema, start auth/ats/application services
#   .\qa\e2e\stack.ps1 down    stop only the processes started by "up"
param([Parameter(Mandatory = $true)][ValidateSet('up', 'down')][string]$Action)

$root = (Resolve-Path "$PSScriptRoot\..\..").Path
$be = Join-Path $root 'backend'
$pidFile = Join-Path $PSScriptRoot '.stack.pids'
$py = Join-Path $be 'ats-service\venv\Scripts\python.exe'

if ($Action -eq 'down') {
  if (Test-Path $pidFile) {
    Get-Content $pidFile | ForEach-Object { taskkill /PID $_ /T /F 2>$null | Out-Null }
    Remove-Item $pidFile -Force
  }
  'QA stack stopped'; return
}

# --- database
$devUrl = ((Get-Content (Join-Path $be 'application-service\.env')) | Where-Object { $_ -match '^DATABASE_URL=' } | Select-Object -First 1) -replace '^DATABASE_URL=', '' -replace '"', ''
$qaUrl = $devUrl -replace '/[^/?]+(\?|$)', '/jobportal_qa$1'
$env:QA_ADMIN_URL = $devUrl
& $py (Join-Path $PSScriptRoot 'create_db.py')
Push-Location (Join-Path $be 'auth-service')
$env:DATABASE_URL = $qaUrl
npx prisma db push --skip-generate --accept-data-loss 2>&1 | Select-Object -Last 2
Pop-Location

# --- shared env for the QA processes (overrides .env because dotenv does not override existing vars)
$env:DATABASE_URL = $qaUrl
$env:INTERNAL_SERVICE_KEY = 'qa-internal-key-0123456789-abcdefghijklmnop'
$env:GEMINI_API_KEY = 'qa-dummy'
$env:NOTIFICATION_SERVICE_URL = 'http://localhost:1'
$env:AI_SERVICE_URL = 'http://localhost:1'
$env:AUTH_SERVICE_URL = 'http://localhost:13001'
$env:ATS_SERVICE_URL = 'http://localhost:18003'
$env:ALLOWED_ORIGINS = 'http://localhost:3000'
$env:AUTH_RATE_LIMIT_MAX = '1000'
$env:RATE_LIMIT_MAX = '100000'

$pids = @()
$env:PORT = '13001'
$p = Start-Process cmd.exe -ArgumentList '/c', 'npm run dev' -WorkingDirectory (Join-Path $be 'auth-service') -WindowStyle Minimized -PassThru; $pids += $p.Id
$env:PORT = '13003'
$p = Start-Process cmd.exe -ArgumentList '/c', 'npm run dev' -WorkingDirectory (Join-Path $be 'application-service') -WindowStyle Minimized -PassThru; $pids += $p.Id
$p = Start-Process $py -ArgumentList '-m', 'uvicorn', 'main:app', '--port', '18003' -WorkingDirectory (Join-Path $be 'ats-service') -WindowStyle Minimized -PassThru; $pids += $p.Id
$pids | Set-Content $pidFile

foreach ($u in 'http://localhost:13001/api/v1/auth/me', 'http://localhost:13003/api/v1/applications/rejection-reasons', 'http://localhost:18003/docs') {
  $ok = $false
  for ($i = 0; $i -lt 40 -and -not $ok; $i++) {
    try { Invoke-WebRequest -UseBasicParsing $u -TimeoutSec 3 | Out-Null; $ok = $true } catch { if ($_.Exception.Response) { $ok = $true } else { Start-Sleep 2 } }
  }
  "$u -> " + $(if ($ok) { 'up' } else { 'NOT UP' })
}
