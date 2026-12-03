# Feasibility spike (Step 2): whole core + gNB + one synthetic UE, then checks. Lab-only, internal network.
# Usage: powershell -File lab/spike.ps1 [-Down]
param([switch]$Down)
$ErrorActionPreference = "Stop"
Set-Location (Split-Path $PSScriptRoot)
$compose = "lab/docker-compose.yml"
if ($Down) { docker compose -f $compose --profile spike down -v; exit }
python -m testbed5g.subscribers
$ue = (Get-Content lab/state/ue_credentials.json -Raw | ConvertFrom-Json)[0]
$env:SPIKE_UE_KEY = $ue.k; $env:SPIKE_UE_OPC = $ue.opc
docker compose -f $compose up -d mongodb
Start-Sleep 8
Get-Content lab/state/subscribers.jsonl | docker exec -i fivegtb-mongodb-1 mongoimport --quiet --db open5gs --collection subscribers --drop
docker compose -f $compose --profile spike up -d
Start-Sleep 45
docker logs fivegtb-ue-spike-1 2>&1 | Select-String "Registration is successful|PDU Session establishment is successful|TUN interface"
docker exec fivegtb-ue-spike-1 ping -c 3 -W 2 -I uesimtun0 10.45.0.1
Write-Output ("internal network: " + (docker network inspect fivegtb_lab --format "{{.Internal}}"))
