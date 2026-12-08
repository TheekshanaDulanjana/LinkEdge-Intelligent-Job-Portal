# Frontend: TypeScript type-check, ESLint, production build, then browser tests (Playwright) with accessibility checks (axe).
# Writes testing\results\frontend\frontend.json. Browser tests use the dev server on port 3000 (started if it is not running) and Google Chrome.
$root = (Resolve-Path "$PSScriptRoot\..\..").Path
$fe = Join-Path $root 'frontend'
$out = Join-Path $root 'testing\results\frontend'
New-Item -ItemType Directory -Force $out | Out-Null
$checks = @()
function Add-Check($area, $name, $ok, $detail) { $script:checks += @{ area = $area; check = $name; status = $(if ($ok) { 'PASS' } else { 'FAIL' }); detail = $detail } }
Push-Location $fe
# 1. type-check
$tsc = (npx tsc --noEmit 2>&1 | Out-String).Trim()
Add-Check 'Static' 'TypeScript type-check (tsc --noEmit)' ($LASTEXITCODE -eq 0) $(if ($LASTEXITCODE -eq 0) { 'No errors' } else { $tsc.Substring(0, [Math]::Min(300, $tsc.Length)) })
# 2. lint
$lint = (npx eslint . -f json 2>$null | Out-String)
try { $l = $lint | ConvertFrom-Json; $e = ($l | Measure-Object errorCount -Sum).Sum; $w = ($l | Measure-Object warningCount -Sum).Sum
  Add-Check 'Static' 'ESLint: no errors' ($e -eq 0) "$e errors, $w warnings" } catch { Add-Check 'Static' 'ESLint ran' $false 'ESLint output could not be read' }
# 3. Playwright (its own server on 3100)
if (-not (Test-Path 'node_modules\@playwright\test')) { npm install --no-audit --no-fund 2>&1 | Out-Null }
$pw = Join-Path $out 'playwright.json'
if (Test-Path $pw) { Remove-Item $pw -Force }
npx playwright test --reporter=json 2>$null | Out-File -Encoding utf8 $pw
Pop-Location
try {
  $r = Get-Content $pw -Raw | ConvertFrom-Json
  function Walk($s) { foreach ($sp in $s.specs) { foreach ($t in $sp.tests) {
      $res = $t.results | Select-Object -Last 1
      $area = if ($sp.title -like 'FE-A11Y*') { 'Accessibility' } else { 'Browser UI' }
      $detail = if ($res.status -eq 'passed') { "$([int]$res.duration) ms" } else { (($res.error.message -replace '\x1b\[[0-9;]*m', '') -split "`n")[0..2] -join ' ' }
      $script:checks += @{ area = $area; check = ($sp.title -replace '^FE-(UI|A11Y) ', ''); status = $(if ($res.status -eq 'passed') { 'PASS' } else { 'FAIL' }); detail = $detail } } }
    foreach ($c in $s.suites) { Walk $c } }
  foreach ($s in $r.suites) { Walk $s }
} catch { Add-Check 'Browser UI' 'Playwright ran' $false 'No Playwright results (see the console)' }
@{ ran_at = (Get-Date).ToString('s'); checks = $checks } | ConvertTo-Json -Depth 5 | Out-File -Encoding utf8 (Join-Path $out 'frontend.json')
"frontend: $((@($checks) | Where-Object { $_.status -eq 'PASS' }).Count) pass, $((@($checks) | Where-Object { $_.status -eq 'FAIL' }).Count) fail"
