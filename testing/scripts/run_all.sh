#!/usr/bin/env bash
# Git Bash / WSL on Windows: delegates to the PowerShell scripts. Usage: bash testing/scripts/run_all.sh [unit|api|integration|frontend|all]
cd "$(dirname "$0")/../.." || exit 1
exec cmd.exe //c "testing\\scripts\\run_all.bat" "${1:-all}"
