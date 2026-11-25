"""Three separate HTTP processes with independent persistent databases."""
import os
import socket
import subprocess
import sys
import time
import uuid

import httpx
import pytest


def test_three_nodes_partition_reconnect_conflict_and_manifest(tmp_path):
    reservations = [socket.socket() for _ in range(3)]
    ports = []
    for sock in reservations:
        sock.bind(("127.0.0.1", 0))
        ports.append(sock.getsockname()[1])
    bases = [f"http://127.0.0.1:{port}" for port in ports]
    processes = []
    client = httpx.Client(timeout=10, trust_env=False)

    def start(index):
        reservations[index].close()
        env = {**os.environ,
               "NODE_ID":f"node{index+1}",
               "DATABASE_URL":f"sqlite:///{(tmp_path/f'node{index+1}.db').as_posix()}",
               **{f"NODE{i+1}_URL":base for i,base in enumerate(bases)}}
        processes.append(subprocess.Popen(
            [sys.executable,"-m","uvicorn","app.main:app","--host","127.0.0.1","--port",str(ports[index])],
            env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL))

    def get(index,path):
        r = client.get(bases[index]+path)
        r.raise_for_status()
        return r.json()

    def post(index,path,payload=None):
        r = client.post(bases[index]+path,json=payload)
        assert r.is_success, r.text
        return r.json()

    def eventually(predicate, timeout=35):
        deadline = time.monotonic()+timeout
        last = None
        while time.monotonic() < deadline:
            try:
                if predicate():
                    return
            except (httpx.HTTPError, KeyError) as exc:
                last = exc
            time.sleep(.25)
        pytest.fail(f"Condition not satisfied within {timeout}s: {last}")

    def code_row(index,code):
        return next((row for row in get(index,"/stations") if row["station_code"]==code),None)

    def converged():
        rows = [get(i,"/sync/manifest") for i in range(3)]
        return all(r["integrity_ok"] and r["pending_operations"]==0 and r["network_mode"]=="connected" for r in rows) and len({r["checksum"] for r in rows})==1

    def create(index,code):
        return post(index,"/stations",{"station_code":code,"connector_type":"CCS","status":"free","max_power_kw":50})

    def patch(index,station,status):
        r = client.patch(bases[index]+f"/stations/{station['id']}/status",json={"status":status})
        assert r.status_code==200, r.text

    try:
        for i in range(3):
            start(i)
        eventually(lambda: all(get(i,"/health")["database"]=="ok" for i in range(3)))
        suffix = uuid.uuid4().hex[:8]
        shared, local_a, local_b = (f"{prefix}-{suffix}" for prefix in ("shared","offline-a","offline-b"))
        create(0,shared)
        eventually(lambda: all(code_row(i,shared) is not None for i in range(3)) and converged())
        assert post(1,"/simulation/isolation",{"enabled":True})["network_isolated"]
        create(0,local_a)
        create(1,local_b)
        assert code_row(0,local_b) is None and code_row(1,local_a) is None
        assert post(1,"/sync/flush")["total_pending"] >= 2
        patch(0,code_row(0,shared),"charging")
        patch(1,code_row(1,shared),"offline")
        assert not post(1,"/simulation/isolation",{"enabled":False})["network_isolated"]
        eventually(converged)
        for i in range(3):
            for code in (local_a,local_b,shared):
                assert sum(r["station_code"]==code for r in get(i,"/stations")) == 1
            assert code_row(i,shared)["status"]=="offline"
        # Delete from a different replica and verify all three retain the tombstone.
        station=code_row(2,shared)
        assert client.delete(bases[2]+f"/stations/{station['id']}").status_code==200
        eventually(lambda: all(code_row(i,shared) is None for i in range(3)) and converged())
        for i in range(3):
            assert post(i,"/sync/flush")["total_pending"]==0
        assert converged()
    finally:
        client.close()
        for sock in reservations:
            sock.close()
        for p in processes:
            p.terminate()
        for p in processes:
            try:
                p.wait(timeout=10)
            except subprocess.TimeoutExpired:
                p.kill()
                p.wait()
