#!/usr/bin/env bash
set -euo pipefail
umask 077
node="${1:-}"
[[ "$node" =~ ^node[123]$ ]] || { echo "Usage: bash scripts/backup-local-db.sh node1|node2|node3"; exit 2; }
dir="${2:-/var/backups/branchdesk}"
mkdir -p "$dir"
mapfile -t ids < <(docker ps -q --filter "label=com.docker.swarm.service.name=branchdesk_${node}-db")
[[ "${#ids[@]}" == 1 ]] || { echo "Expected exactly one local DB container on $node"; exit 1; }
file="$dir/$node-$(date -u +%Y%m%dT%H%M%SZ).dump"
if [[ -e "$file" ]]; then echo "Backup exists: $file"; exit 1; fi
trap 'rm -f -- "$file.part"' EXIT
docker exec "${ids[0]}" pg_dump -U branchdesk -d branchdesk -Fc > "$file.part"
docker exec -i "${ids[0]}" pg_restore -l < "$file.part" >/dev/null
mv -- "$file.part" "$file"
echo "Backup created and archive table of contents checked: $file"
