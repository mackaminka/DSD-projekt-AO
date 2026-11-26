#!/usr/bin/env bash
set -euo pipefail
umask 077
node="${1:-}"
out="${2:-}"
[[ "$node" =~ ^node[123]$ && -n "$out" && ! -e "$out" && ! -e "$out.part" ]] || { echo "Usage: export-recovery-db.sh node1|node2|node3 NEW_DUMP_PATH"; exit 2; }
mapfile -t ids < <(docker ps -q --filter "label=com.docker.swarm.service.name=branchdesk_${node}-db")
[[ ${#ids[@]} == 1 ]]
# Operator must freeze writes and compare surviving manifests first.
[[ "$(docker exec "${ids[0]}" psql -U branchdesk -d branchdesk -Atc "SELECT count(*) FROM sync_outbox WHERE status='pending'")" == 0 ]]
trap 'rm -f -- "$out.part"' EXIT
docker exec "${ids[0]}" pg_dump -U branchdesk -d branchdesk -Fc --exclude-table-data=public.sync_outbox --exclude-table-data=public.applied_operations > "$out.part"
docker exec -i "${ids[0]}" pg_restore -l < "$out.part" >/dev/null
mv -- "$out.part" "$out"
sha256sum "$out"
