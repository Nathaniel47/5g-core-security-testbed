# Stop and remove the lab containers (the subscriber database is kept only while containers exist).
Set-Location (Split-Path $PSScriptRoot)
python -m testbed5g.lab down
