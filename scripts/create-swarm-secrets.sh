#!/usr/bin/env bash
set -euo pipefail
# On manager only. Existing PostgreSQL passwords must match; this does not rotate them.
names=(branchdesk_sync_token)
for n in 1 2 3; do names+=("branchdesk_node$n"_db_url "branchdesk_node$n"_db_password); done
for name in "${names[@]}"; do
  if docker secret inspect "$name" >/dev/null 2>&1; then
    echo "Secret $name already exists. Do not overwrite or delete active secrets." >&2
    exit 1
  fi
done
read -r -s -p 'Current DB password (same on all three nodes): ' password
echo
[[ -n "$password" ]] || { echo "Empty password rejected"; exit 1; }
encoded=$(printf '%s' "$password" | python3 -c 'import sys; from urllib.parse import quote; print(quote(sys.stdin.read(),safe=""),end="")')
for n in 1 2 3; do
  printf '%s' "$password" | docker secret create "branchdesk_node${n}_db_password" - >/dev/null
  printf 'postgresql+psycopg://branchdesk:%s@node%s-db:5432/branchdesk' "$encoded" "$n" | docker secret create "branchdesk_node${n}_db_url" - >/dev/null
done
python3 -c 'import secrets; print(secrets.token_hex(32),end="")' | docker secret create branchdesk_sync_token - >/dev/null
unset password encoded
echo "Secrets created. Use the secure stack override on all three APIs together."
