#!/usr/bin/env bash
set -Eeuo pipefail
# Coordinated release: no mixed old/new sync protocol and no volume deletion.
sha="${1:-}"
[[ "$sha" =~ ^[0-9a-f]{40}$ && "${2:-}" == "--backups-verified" ]] || {
  echo "Usage: bash scripts/deploy-swarm.sh FULL_MAIN_SHA --backups-verified [--secure]" >&2
  exit 2
}
[[ "$#" -le 3 && ( -z "${3:-}" || "$3" == "--secure" ) ]] || exit 2
cd "$(dirname "$0")/.."
export BRANCHDESK_IMAGE="ghcr.io/mackaminka/dsd-projekt-ao:sha-$sha"
# Direct endpoints work for both the old ingress stack and the new host ports.
export BRANCHDESK_NODE1_IP="${BRANCHDESK_NODE1_IP:-${BRANCHDESK_MANAGER_IP:-100.109.121.125}}"
export BRANCHDESK_NODE2_IP="${BRANCHDESK_NODE2_IP:-100.84.65.31}"
export BRANCHDESK_NODE3_IP="${BRANCHDESK_NODE3_IP:-100.99.126.103}"
configs=(-c docker/docker-stack.yml)
if [[ "${3:-}" == "--secure" ]]; then
  configs+=(-c docker/docker-stack.secure.yml)
  for n in 1 2 3; do
    docker secret inspect "branchdesk_node${n}_db_url" "branchdesk_node${n}_db_password" >/dev/null
  done
  docker secret inspect branchdesk_sync_token >/dev/null
else
  # Refuse to silently remove configured secrets/authentication.
  for n in 1 2 3; do
    if docker service inspect "branchdesk_node$n" --format '{{json .Spec.TaskTemplate.ContainerSpec.Secrets}}' | grep -q 'SecretName'; then
      echo "Existing deployment uses secrets; rerun with --secure." >&2; exit 1
    fi
  done
fi
# sudo may run Git in a checkout owned by the operator. Scope trust to this directory only.
git -c safe.directory="$PWD" merge-base --is-ancestor "$sha" HEAD || { echo "Image SHA is not an ancestor of checked-out commit"; exit 1; }
git -c safe.directory="$PWD" cat-file -e "$sha:migrations/versions/20261125_0002_station_versions.py" || { echo "Refusing pre-0.6 image"; exit 1; }
[[ "$(docker node ls --format '{{.Status}} {{.Availability}}' | grep -cx 'Ready Active')" == 3 ]] || {
  echo "Expected three Ready/Active Swarm hosts" >&2; exit 1;
}
services=$(docker stack services branchdesk --format '{{.Name}} {{.Replicas}}')
for n in 1 2 3; do
  grep -qx "branchdesk_node$n 1/1" <<< "$services"
  grep -qx "branchdesk_node$n-db 1/1" <<< "$services"
done
# Preserve the exact live database image and named volume on each host.
# Never infer a replacement mount, silently switch storage, or upgrade PostgreSQL.
db_config=$(python3 scripts/live-db-config.py --check)
while IFS='=' read -r key value; do
  export "$key=$value"
done <<< "$db_config"
python3 scripts/live-db-config.py --check
# Validate and pull before downtime. User must freeze writes and verify all three backups first.
docker stack config "${configs[@]}" >/dev/null
# A dry-run does not check remote files; operator must verify local container mounts on all hosts.
docker pull "$BRANCHDESK_IMAGE"
before=$(python3 scripts/check-cluster.py --manifest)
printf "%s\\n" "$before"
expected=$(sed -n 's/^SHA-256: //p' <<< "$before")
[[ "$expected" =~ ^[0-9a-f]{64}$ ]]
# A new release must never run alongside an old writer during migration.
trap 'echo "Release interrupted. Do NOT delete volumes or blindly roll back to the old protocol. Inspect services/logs and docs/08-upgrade-0.6.md." >&2' ERR
docker service scale --detach=false branchdesk_node1=0 branchdesk_node2=0 branchdesk_node3=0
docker stack deploy --with-registry-auth --resolve-image always "${configs[@]}" branchdesk
# A successful HTTP response alone is not enough: all six tasks must converge.
deadline=$((SECONDS+300))
while :; do
  services=$(docker stack services branchdesk --format '{{.Name}} {{.Replicas}}')
  if [[ "$(grep -cE '^branchdesk_node[123](-db)? 1/1$' <<< "$services")" == 6 ]]; then break; fi
  (( SECONDS < deadline )) || { echo "Services did not converge" >&2; exit 1; }
  sleep 5
done
python3 scripts/live-db-config.py --check
after=$(python3 scripts/check-cluster.py --manifest --wait 240)
printf '%s\n' "$after"
[[ "$(sed -n 's/^SHA-256: //p' <<< "$after")" == "$expected" ]] || { echo "Manifest changed during frozen deployment" >&2; exit 1; }
services=$(docker stack services branchdesk --format '{{.Name}} {{.Replicas}}')
for n in 1 2 3; do
  grep -qx "branchdesk_node$n 1/1" <<< "$services"
  grep -qx "branchdesk_node$n-db 1/1" <<< "$services"
done
docker stack services branchdesk
echo "Release verified. Record results in PROJECT_STATE and PROJECT_LOG before resuming writes."
