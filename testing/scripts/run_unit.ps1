# Unit tests: Python (ATS + interview services) and Jest (auth, job, application, notification services).
# Writes one JSON per test file to testing\results\unit. No database or network needed.
$root = (Resolve-Path "$PSScriptRoot\..\..").Path
$out = Join-Path $root 'testing\results\unit'
New-Item -ItemType Directory -Force $out | Out-Null
Get-ChildItem $out -Filter *.json | Remove-Item -Force
$env:PYTHONWARNINGS = 'ignore'; $env:PYTHONIOENCODING = 'utf-8'
$runner = Join-Path $PSScriptRoot 'run_unittest_module.py'
$plain = Join-Path $root 'qa\run_tests.py'
$failed = 0

# Python: plain test_* functions (run_tests.py) and unittest classes (run_unittest_module.py)
$py = @(
  @('ats-service', 'test_api_flow', 'plain'), @('ats-service', 'test_extended_taxonomy', 'plain'), @('ats-service', 'test_parsing_benchmark', 'plain'),
  @('ats-service', 'test_truthful_decisions', 'plain'), @('ats-service', 'test_standard_taxonomy', 'unittest'),
  @('interview-service', 'test_injection', 'plain'), @('interview-service', 'test_references', 'unittest'), @('interview-service', 'test_rubric', 'unittest')
)
foreach ($t in $py) {
  $svc = Join-Path $root "backend\$($t[0])"; $exe = Join-Path $svc 'venv\Scripts\python.exe'
  if (-not (Test-Path $exe)) { Write-Host "SKIP $($t[0]): no venv at $exe"; continue }
  Push-Location $svc
  $json = Join-Path $out "$($t[0])__$($t[1]).json"
  $log = Join-Path $env:TEMP "unit_$($t[1]).log"
  if ($t[2] -eq 'plain') { & $exe $plain "tests\$($t[1]).py" $json *> $log }
  else { & $exe $runner "tests.$($t[1])" $json *> $log }
  Get-Content $log -Tail 1 -ErrorAction SilentlyContinue | ForEach-Object { $_.Substring(0, [Math]::Min(150, $_.Length)) }
  if ($LASTEXITCODE -ne 0) { $failed++ }
  Pop-Location
}
# Jest
foreach ($s in 'auth-service', 'job-service', 'application-service', 'notification-service') {
  Push-Location (Join-Path $root "backend\$s")
  if (-not (Test-Path 'node_modules\jest')) { npm install --no-audit --no-fund 2>&1 | Out-Null }
  $log = Join-Path $env:TEMP "unit_jest_$s.log"
  node node_modules\jest\bin\jest.js --silent --runInBand --json --outputFile="$out\jest__$s.json" *> $log
  Get-Content $log -Tail 4 -ErrorAction SilentlyContinue | ForEach-Object { $_.Substring(0, [Math]::Min(150, $_.Length)) }
  if ($LASTEXITCODE -ne 0) { $failed++ }
  Pop-Location
}
Write-Host "unit: $failed failing group(s)"
exit 0
