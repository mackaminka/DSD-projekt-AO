"""Read the actual Swarm service specs; refuse unsafe database changes."""
import argparse
import json
import os
import re
import shlex
import subprocess


def read_config(specs, env):
    result = {}
    seen = set()
    for n, spec in enumerate(specs, 1):
        template = spec["TaskTemplate"]
        container = template["ContainerSpec"]
        mounts = container.get("Mounts") or []
        matches = [m for m in mounts if m.get("Target") == "/var/lib/postgresql"]
        if len(matches) != 1 or matches[0].get("Type") != "volume" or matches[0].get("ReadOnly"):
            raise ValueError(f"node{n}: missing writable explicit PostgreSQL volume")
        volume = matches[0].get("Source", "")
        if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_.-]*", volume) or re.fullmatch(r"[0-9a-f]{64}", volume):
            raise ValueError(f"node{n}: missing or anonymous volume")
        if volume in seen:
            raise ValueError("Database volume names must be distinct")
        seen.add(volume)
        if n == 2 and volume == "branchdesk_node2-db-data":
            raise ValueError("node2: refusing known damaged original volume")
        image = container["Image"]
        if not re.fullmatch(r"(?:docker.io/library/)?postgres:[^@]+@sha256:[0-9a-f]{64}", image):
            raise ValueError(f"node{n}: database image is not pinned to a digest")
        if [c.replace(" ", "") for c in template["Placement"]["Constraints"]] != [f"node.labels.branchdesk-node==node{n}"]:
            raise ValueError(f"node{n}: unexpected placement")
        for suffix, value in (("DB_VOLUME", volume), ("DB_IMAGE", image)):
            key = f"BRANCHDESK_NODE{n}_{suffix}"
            if env.get(key) and env[key] != value:
                raise ValueError(f"{key}: configured value differs from live service; refusing deployment")
            result[key] = value
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--shell", action="store_true")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    specs = []
    for n in range(1, 4):
        raw = subprocess.check_output(["docker", "service", "inspect", f"branchdesk_node{n}-db"], text=True)
        specs.append(json.loads(raw)[0]["Spec"])
    config = read_config(specs, os.environ)
    if args.shell:
        for key, value in config.items():
            print(f"export {key}={shlex.quote(value)}")
    else:
        for key, value in config.items():
            print(f"{key}={value}")


if __name__ == "__main__":
    main()
