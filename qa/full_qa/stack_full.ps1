# Full isolated QA stack: auth 13001, job 13002, application 13003, ai 18002, ats 18003, interview 18004. DB: jobportal_qa (never the dev DB).
#   .\qa\full_qa\stack_full.ps1 up | down
param([Parameter(Mandatory = $true)][ValidateSet('up', 'down')][string]$Action)
$root = (Resolve-Path "$PSScriptRoot\..\..").Path
$be = Join-Path $root 'backend'
$pidFile = Join-Path $PSScriptRoot '.stack.pids'
$py = Join-Path $be 'ats-service\venv\Scripts\python.exe'
if ($Action -eq 'down') {
  if (Test-Path $pidFile) { Get-Content $pidFile | ForEach-Object { taskkill /PID $_ /T /F 2>$null | Out-Null }; Remove-Item $pidFile -Force }
  'QA stack stopped'; return
}
$devUrl = ((Get-Content (Join-Path $be 'application-service\.env')) | Where-Object { $_ -match '^DATABASE_URL=' } | Select-Object -First 1) -replace '^DATABASE_URL=', '' -replace '"', ''
$qaUrl = $devUrl -replace '/[^/?]+(\?|$)', '/jobportal_qa$1'
$env:QA_ADMIN_URL = $devUrl
& $py (Join-Path $root 'qa\e2e\create_db.py')
Push-Location (Join-Path $be 'auth-service'); $env:DATABASE_URL = $qaUrl
npx prisma db push --skip-generate --accept-data-loss 2>&1 | Select-Object -Last 2
Pop-Location
$env:DATABASE_URL = $qaUrl
$env:INTERNAL_SERVICE_KEY = 'qa-internal-key-0123456789-abcdefghijklmnop'
$env:GEMINI_API_KEY = 'qa-dummy'
$env:NOTIFICATION_SERVICE_URL = 'http://localhost:1'
$env:AI_SERVICE_URL = 'http://localhost:18002'
$env:AUTH_SERVICE_URL = 'http://localhost:13001'
$env:JOB_SERVICE_URL = 'http://localhost:13002'
$env:ATS_SERVICE_URL = 'http://localhost:18003'
$env:ALLOWED_ORIGINS = 'http://localhost:3000'
$env:AUTH_RATE_LIMIT_MAX = '1000'
$env:RATE_LIMIT_MAX = '100000'
$pids = @()
foreach ($s in @(@('auth-service', 13001), @('job-service', 13002), @('application-service', 13003))) {
  $env:PORT = [string]$s[1]
  $p = Start-Process cmd.exe -ArgumentList '/c', 'npm run dev' -WorkingDirectory (Join-Path $be $s[0]) -WindowStyle Hidden -PassThru; $pids += $p.Id
}
foreach ($s in @(@('ats-service', 18003), @('ai-service', 18002), @('interview-service', 18004))) {
  $svpy = Join-Path $be "$($s[0])\venv\Scripts\python.exe"
  $p = Start-Process $svpy -ArgumentList '-m', 'uvicorn', 'main:app', '--port', ('' + $s[1]) -WorkingDirectory (Join-Path $be $s[0]) -WindowStyle Hidden -RedirectStandardOutput (Join-Path $env:TEMP "qa_$($s[0]).out.log") -RedirectStandardError (Join-Path $env:TEMP "qa_$($s[0]).err.log") -PassThru; $pids += $p.Id
}
$pids | Set-Content $pidFile
foreach ($u in 'http://localhost:13001/health', 'http://localhost:13002/api/v1/jobs', 'http://localhost:13003/health', 'http://localhost:18002/health', 'http://localhost:18003/health', 'http://localhost:18004/health') {
  $ok = $false
  for ($i = 0; $i -lt 40 -and -not $ok; $i++) {
    try { Invoke-WebRequest -UseBasicParsing $u -TimeoutSec 3 | Out-Null; $ok = $true } catch { if ($_.Exception.Response) { $ok = $true } else { Start-Sleep 2 } }
  }
  "$u -> " + $(if ($ok) { 'up' } else { 'NOT UP' })
}
