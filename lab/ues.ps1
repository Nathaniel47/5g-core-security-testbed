# Start, list or stop simulated phones. Examples:
#   powershell -File lab/ues.ps1 start 1 10     (phones 1..10, 150 ms apart)
#   powershell -File lab/ues.ps1 list
#   powershell -File lab/ues.ps1 stop
Set-Location (Split-Path $PSScriptRoot)
python -m testbed5g.ues @args
