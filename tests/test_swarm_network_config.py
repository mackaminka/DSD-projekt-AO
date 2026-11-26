"""Regression checks for the direct-host Swarm deployment contract."""
import importlib.util
from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parents[1]


def test_swarm_ports_and_peer_addresses():
    stack = yaml.safe_load((ROOT / "docker/docker-stack.yml").read_text())
    for i in range(1, 4):
        service = stack["services"][f"node{i}"]
        assert service["ports"] == [{"target":8000,"published":8000+i,"protocol":"tcp","mode":"host"}]
        assert service["deploy"]["placement"]["constraints"] == [f"node.labels.branchdesk-node == node{i}"]
        assert service["networks"] == ["branchdesk-overlay"]
        assert f"@node{i}-db:5432/" in service["environment"]["DATABASE_URL"]
        for j, ip in enumerate(("100.109.121.125","100.84.65.31","100.99.126.103"),1):
            assert service["environment"][f"NODE{j}_URL"] == f"http://${{BRANCHDESK_NODE{j}_IP:-{ip}}}:800{j}"
        db = stack["services"][f"node{i}-db"]
        assert "ports" not in db
        assert db["volumes"] == [f"node{i}-db-data:/var/lib/postgresql"]
        assert db["deploy"]["restart_policy"]["condition"] == "any"
        assert service["deploy"]["restart_policy"]["condition"] == "any"
        assert "@sha256:" in db["image"]
        default_volume = f"branchdesk_node{i}-db-" + ("recovered-20261126" if i == 2 else "data")
        assert stack["volumes"][f"node{i}-db-data"]["name"] == f"${{BRANCHDESK_NODE{i}_DB_VOLUME:-{default_volume}}}"


def test_preflight_uses_each_host(monkeypatch):
    spec = importlib.util.spec_from_file_location("cluster_check",ROOT/"scripts/check-cluster.py")
    check = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(check)
    ips = ["100.64.1.1","100.64.1.2","100.64.1.3"]
    for i, ip in enumerate(ips,1):
        monkeypatch.setenv(f"BRANCHDESK_NODE{i}_IP",ip)
    assert list(check.direct_ips()) == ips
    visited = []
    def fake_get(base,path):
        i = ips.index(base.split(":")[1].removeprefix("//"))+1
        assert base == f"http://{ips[i-1]}:800{i}"
        visited.append((i,path))
        return {"/health":{"node_id":f"node{i}","database":"ok","network_mode":"connected"},
                "/sync/status":{"pending_count":0},
                "/stations":[],
                "/sync/manifest":{"node_id":f"node{i}","network_mode":"connected","integrity_ok":True,"pending_operations":0,"checksum":"same"}}[path]
    monkeypatch.setattr(check,"get",fake_get)
    check.verify(ips,True)
    assert len(visited)==12
