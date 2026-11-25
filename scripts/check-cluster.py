"""Read-only deployment gate; compare replicas via their published API ports."""
import argparse
import ipaddress
import json
import os
import time
from urllib.request import urlopen


def get(base, path):
    with urlopen(base + path, timeout=8) as response:
        return json.load(response)


DEFAULT_IPS = ("100.109.121.125", "100.84.65.31", "100.99.126.103")


def direct_ips():
    return tuple(str(ipaddress.IPv4Address(os.getenv(f"BRANCHDESK_NODE{i}_IP", default)))
                 for i, default in enumerate(DEFAULT_IPS, 1))


def verify(ips, require_manifest):
    snapshots = []
    hashes = []
    for i in range(1, 4):
        base = f"http://{ips[i-1]}:{8000+i}"
        node = f"node{i}"
        health = get(base, "/health")
        if (health.get("node_id"),health.get("database"),health.get("network_mode")) != (node,"ok","connected"):
            raise RuntimeError(f"{node}: wrong identity, database unavailable or isolated: {health}")
        status = get(base, "/sync/status")
        if status["pending_count"] != 0:
            raise RuntimeError(f"{node}: {status['pending_count']} pending; drain without deleting them")
        records = get(base, "/stations")
        canonical = sorted([{k:v for k,v in row.items() if k != "id"} for row in records],key=lambda row:row["station_code"])
        snapshots.append(canonical)
        if require_manifest:
            manifest = get(base, "/sync/manifest")
            if manifest.get("node_id") != node or manifest.get("network_mode") != "connected" or not manifest.get("integrity_ok") or manifest.get("pending_operations") != 0:
                raise RuntimeError(f"{node}: manifest not healthy")
            hashes.append(manifest["checksum"])
        print(f"{node}: {len(records)} stations, pending=0", flush=True)
    if snapshots[1:] != snapshots[:1]*2:
        raise RuntimeError("Replicas contain different records; reconcile before deployment")
    if require_manifest and len(set(hashes)) != 1:
        raise RuntimeError("Manifest hashes differ")
    if hashes:
        print("SHA-256:", hashes[0], flush=True)
    print("Cluster snapshot verified.", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--ip", type=ipaddress.IPv4Address, help="Legacy ingress-only mode: all ports on one host. Do not use for 0.6.1 host ports.")
    for i, default in enumerate(direct_ips(), 1):
        parser.add_argument(f"--node{i}-ip", type=ipaddress.IPv4Address, default=default)
    parser.add_argument("--manifest", action="store_true")
    parser.add_argument("--wait", type=int, default=0)
    args = parser.parse_args()
    deadline = time.monotonic() + args.wait
    while True:
        try:
            ips = [str(args.ip)] * 3 if args.ip else [str(getattr(args, f"node{i}_ip")) for i in range(1,4)]
            verify(ips,args.manifest)
            break
        except Exception as error:
            if time.monotonic() >= deadline:
                raise SystemExit(str(error))
            print(f"Waiting for healthy cluster: {error}", flush=True)
            time.sleep(5)
