import importlib.util
from pathlib import Path
import pytest

spec = importlib.util.spec_from_file_location("live_db", Path(__file__).resolve().parents[1] / "scripts/live-db-config.py")
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


def specs():
    return [{"TaskTemplate": {"ContainerSpec": {"Image": "postgres:18-alpine@sha256:" + "a"*64, "Mounts": [{"Type":"volume", "Source":f"branchdesk_node{n}-db-safe", "Target":"/var/lib/postgresql"}]}, "Placement":{"Constraints":[f"node.labels.branchdesk-node == node{n}"]}}} for n in range(1,4)]


def test_preserves_live_config():
    assert mod.read_config(specs(), {})["BRANCHDESK_NODE2_DB_VOLUME"] == "branchdesk_node2-db-safe"


@pytest.mark.parametrize("source", ["", "a"*64, "branchdesk_node2-db-data"])
def test_refuses_unsafe_mount(source):
    data = specs()
    data[1]["TaskTemplate"]["ContainerSpec"]["Mounts"][0]["Source"] = source
    with pytest.raises(ValueError):
        mod.read_config(data, {})


def test_refuses_mismatch():
    with pytest.raises(ValueError):
        mod.read_config(specs(), {"BRANCHDESK_NODE2_DB_VOLUME": "other"})


def test_refuses_no_mount():
    data = specs()
    data[1]["TaskTemplate"]["ContainerSpec"]["Mounts"] = None
    with pytest.raises(ValueError):
        mod.read_config(data, {})
