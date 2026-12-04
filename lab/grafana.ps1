# Starts Grafana (http://127.0.0.1:3000, user admin). Refuses to start without a password you set.
if (-not $env:FIVEGTB_GRAFANA_ADMIN_PASSWORD) {
    Write-Error "Set FIVEGTB_GRAFANA_ADMIN_PASSWORD in your environment first (pick your own)."
    exit 1
}
docker compose -f "$PSScriptRoot/docker-compose.yml" --profile grafana up -d grafana
