# Integration test: login -> apply -> ATS -> reject (evidence gate) -> audit -> privacy, across the auth, application and ATS services
# and a real PostgreSQL database. Uses the isolated database jobportal_qa and ports 13001/13003/18003. The dev database is never touched.
$root = (Resolve-Path "$PSScriptRoot\..\..").Path
$be = Join-Path $root 'backend'
$out = Join-Path $root 'testing\results\integration'
New-Item -ItemType Directory -Force $out | Out-Null
$dev = ((Get-Content (Join-Path $be 'application-service\.env')) | Where-Object { $_ -match '^DATABASE_URL=' } | Select-Object -First 1) -replace '^DATABASE_URL=', '' -replace '"', ''
$qa = $dev -replace '/[^/?]+(\?|$)', '/jobportal_qa$1'
if (-not $qa.Split('?')[0].EndsWith('/jobportal_qa')) { throw 'refusing to run: not the QA database' }
$py = Join-Path $be 'ats-service\venv\Scripts\python.exe'
& (Join-Path $root 'qa\e2e\stack.ps1') up | Out-Null
try {
  $env:DATABASE_URL = $qa; $env:QA_DB_URL = $qa; $env:PYTHONIOENCODING = 'utf-8'
  $env:NODE_PATH = Join-Path $be 'auth-service\node_modules'
  $seed = Join-Path $out 'seed.json'
  $txt = (node (Join-Path $root 'qa\e2e\seed.js') 2>$null) -join ''
  [IO.File]::WriteAllText($seed, $txt, (New-Object Text.UTF8Encoding $false))
  & $py (Join-Path $root 'qa\e2e\flow_test.py') $seed 2>&1 | Select-Object -Last 3
  Copy-Item (Join-Path $root 'qa\results\e2e_flow.json') (Join-Path $out 'e2e_flow.json') -Force
} finally { & (Join-Path $root 'qa\e2e\stack.ps1') down | Out-Null }
