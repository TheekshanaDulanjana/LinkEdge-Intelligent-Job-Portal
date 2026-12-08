@echo off
REM Run from the project root (LinkEdge):   testing\scripts\run_all.bat [unit|api|integration|frontend|all]
REM A single category only refreshes that category; the others keep their last saved results.
setlocal
cd /d "%~dp0\..\.."
set CAT=%1
if "%CAT%"=="" set CAT=all
set PS=powershell -NoProfile -ExecutionPolicy Bypass -File
if /i "%CAT%"=="all"         goto unit
if /i "%CAT%"=="unit"        goto unit
if /i "%CAT%"=="api"         goto api
if /i "%CAT%"=="integration" goto integration
if /i "%CAT%"=="frontend"    goto frontend
echo Unknown category "%CAT%". Use unit, api, integration, frontend or all.
exit /b 1
:unit
echo === UNIT TESTS ===
%PS% testing\scripts\run_unit.ps1
if /i "%CAT%"=="unit" goto report
:api
echo === BACKEND API TESTS (about 5 minutes) ===
%PS% testing\scripts\run_api.ps1
if /i "%CAT%"=="api" goto report
:integration
echo === INTEGRATION TESTS ===
%PS% testing\scripts\run_integration.ps1
if /i "%CAT%"=="integration" goto report
:frontend
echo === FRONTEND TESTS ===
%PS% testing\scripts\run_frontend.ps1
:report
echo === REPORTS ===
backend\ats-service\venv\Scripts\python.exe testing\scripts\generate_reports.py
if exist testing\reports\SkillSync_Test_Results.html start "" testing\reports\SkillSync_Test_Results.html
