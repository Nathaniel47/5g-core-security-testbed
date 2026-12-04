# Remove everything including volumes, then start fresh.
Set-Location (Split-Path $PSScriptRoot)
python -m testbed5g.lab reset
