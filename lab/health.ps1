# Report each container, the gNB attachment and Prometheus scraping; exit code 1 if unhealthy.
Set-Location (Split-Path $PSScriptRoot)
python -m testbed5g.health
exit $LASTEXITCODE
