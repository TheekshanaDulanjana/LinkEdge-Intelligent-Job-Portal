# Backend API tests: 209 automated cases against the six services running on the isolated QA stack
# (auth 13001, job 13002, application 13003, ai 18002, ats 18003, interview 18004; database jobportal_qa). Takes about 4-5 minutes.
$root = (Resolve-Path "$PSScriptRoot\..\..").Path
$be = Join-Path $root 'backend'
$out = Join-Path $root 'testing\results\api'
New-Item -ItemType Directory -Force $out | Out-Null
$dev = ((Get-Content (Join-Path $be 'application-service\.env')) | Where-Object { $_ -match '^DATABASE_URL=' } | Select-Object -First 1) -replace '^DATABASE_URL=', '' -replace '"', ''
$qa = $dev -replace '/[^/?]+(\?|$)', '/jobportal_qa$1'
if (-not $qa.Split('?')[0].EndsWith('/jobportal_qa')) { throw 'refusing to run: not the QA database' }
$py = Join-Path $be 'ats-service\venv\Scripts\python.exe'
& (Join-Path $root 'qa\full_qa\stack_full.ps1') up | Out-Null
try {
  $env:DATABASE_URL = $qa; $env:QA_DB_URL = $qa; $env:PYTHONIOENCODING = 'utf-8'
  $env:NODE_PATH = Join-Path $be 'auth-service\node_modules'
  $seedFile = Join-Path $root 'qa\full_qa\seed.out.json'
  $txt = (node (Join-Path $root 'qa\full_qa\seed_full.js') 2>$null) -join ''
  [IO.File]::WriteAllText($seedFile, $txt, (New-Object Text.UTF8Encoding $false))
  # Start-Process with redirected output: running it in the foreground can hang on the service restart pipes.
  $result = Join-Path $root 'qa\results\full_qa_run.json'
  if (Test-Path $result) { Remove-Item $result -Force }   # so an old result can never be mistaken for this run
  $args2 = @('"' + (Join-Path $root 'qa\full_qa\run_all.py') + '"', '"' + $seedFile + '"')   # quoted: the project path contains spaces
  $p = Start-Process -FilePath $py -ArgumentList $args2 -WorkingDirectory $root `
        -RedirectStandardOutput (Join-Path $out 'console.txt') -RedirectStandardError (Join-Path $out 'console.err.txt') -WindowStyle Hidden -PassThru
  while (-not $p.HasExited) { Start-Sleep -Seconds 3 }   # not -Wait: that would also wait for the services the harness restarts
  Get-Content (Join-Path $out 'console.txt') -Tail 3
  $null = $p.WaitForExit()
  # The runner exits non-zero when some test cases fail; that is a result, not a crash. Only a missing result file is an error.
  if (-not (Test-Path $result)) { Write-Host "API run produced no result; see $out\console.err.txt"; return }
  Copy-Item $result (Join-Path $out 'full_qa_run.json') -Force
} finally { & (Join-Path $root 'qa\full_qa\stack_full.ps1') down | Out-Null }
