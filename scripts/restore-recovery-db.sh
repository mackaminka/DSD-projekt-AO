#!/usr/bin/env bash
set -euo pipefail
node="${1:-}"
volume="${2:-}"
dump="${3:-}"
[[ "$node" =~ ^node[123]$ && -n "$volume" && -r "$dump" && "${4:-}" == "--api-scaled-zero" ]] || { echo "Usage: restore-recovery-db.sh nodeN NEW_VOLUME DUMP --api-scaled-zero"; exit 2; }
[[ "$volume" != branchdesk_node2-db-data ]]
[[ -z "$(docker ps -q --filter "label=com.docker.swarm.service.name=branchdesk_${node}")" ]]
mapfile -t ids < <(docker ps -q --filter "label=com.docker.swarm.service.name=branchdesk_${node}-db")
[[ ${#ids[@]} == 1 ]]
cid="${ids[0]}"
actual=$(docker inspect "$cid" --format '{{range .Mounts}}{{if eq .Destination "/var/lib/postgresql"}}{{.Name}}{{end}}{{end}}')
[[ "$actual" == "$volume" && -n "$actual" ]]
docker exec "$cid" pg_isready -U branchdesk -d branchdesk
[[ "$(docker exec "$cid" psql -U branchdesk -d branchdesk -Atc "SELECT count(*) FROM pg_tables WHERE schemaname='public'")" == 0 ]]
docker exec -i "$cid" pg_restore -l < "$dump" >/dev/null
docker exec -i "$cid" pg_restore -U branchdesk -d branchdesk --no-owner --no-privileges --single-transaction --exit-on-error < "$dump"
docker exec "$cid" psql -U branchdesk -d branchdesk -v ON_ERROR_STOP=1 -c 'SELECT count(*) FROM charging_stations;' -c 'SELECT count(*) FROM station_versions;' -c "SELECT count(*) FROM sync_outbox WHERE status='pending';"
echo "Restore completed; verify expected counts before enabling API, then compare manifests."
