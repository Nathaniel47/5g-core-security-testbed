# Start the lab (seeds 200 synthetic subscribers, checks the network is internal, waits for the gNB).
Set-Location (Split-Path $PSScriptRoot)
python -m testbed5g.lab up
