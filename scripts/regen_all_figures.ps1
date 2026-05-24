$ErrorActionPreference = "Stop"
$root = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
Set-Location $root
$env:PYTHONPATH = $root
& "$root\.venv\Scripts\python.exe" "$root\scripts\regen_all_figures.py"
