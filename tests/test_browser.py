"""Opt-in real Chromium regression; CI installs playwright in its browser job."""
import os
import socket
import subprocess
import sys
import time
import uuid
import httpx
import pytest

pw = pytest.importorskip("playwright.sync_api")


def test_delete_apostrophe_in_real_browser(tmp_path):
    with socket.socket() as sock:
        sock.bind(("127.0.0.1",0))
        port = sock.getsockname()[1]
    base = f"http://127.0.0.1:{port}"
    env = {**os.environ,"DATABASE_URL":f"sqlite:///{(tmp_path/'browser.db').as_posix()}"}
    server = subprocess.Popen([sys.executable,"-m","uvicorn","app.main:app","--host","127.0.0.1","--port",str(port)],env=env)
    try:
        for _ in range(60):
            try:
                if httpx.get(base+"/health",timeout=1).json()["status"] == "ok":
                    break
            except Exception:
                time.sleep(0.25)
        else:
            pytest.fail("Browser test server did not start")
        code = "They're taking the hobbits " + uuid.uuid4().hex[:8]
        res = httpx.post(base+"/stations",json={"station_code":code,"connector_type":"CCS","status":"free","max_power_kw":50},timeout=10)
        assert res.status_code == 201
        station_id = res.json()["id"]
        with pw.sync_playwright() as playwright:
            browser = playwright.chromium.launch(headless=True)
            page = browser.new_page()
            page.goto(base+"/dashboard",wait_until="domcontentloaded")
            button = page.locator(f'button[data-delete-id="{station_id}"]')
            button.click()
            assert page.locator("#delete-dialog").is_visible()
            assert code in page.locator("#delete-question").inner_text()
            page.locator("#delete-cancel").click()
            assert httpx.get(base+f"/stations/{station_id}").status_code == 200
            button.click()
            page.locator("#delete-confirm").click()
            page.locator("#delete-dialog").wait_for(state="hidden")
            button.wait_for(state="detached")
            assert httpx.get(base+f"/stations/{station_id}").status_code == 404

            # Even a misleading API flag cannot turn a checksum mismatch green.
            manifests = [
                {
                    "node_id": f"node{index}", "network_mode": "connected",
                    "record_count": 12 if index == 2 else 7,
                    "tombstone_count": 9 if index == 2 else 14,
                    "integrity_ok": True, "pending_operations": 0,
                    "checksum": "b" * 64 if index == 2 else "a" * 64,
                }
                for index in range(1, 4)
            ]
            page.route("**/sync/manifests", lambda route: route.fulfill(
                json={"consistent": True, "nodes": manifests},
            ))
            page.route("**/sync/flush", lambda route: route.fulfill(
                json={"delivered": 0, "total_pending": 0},
            ))
            page.get_by_role("button", name="Porovnať uzly").click()
            pw.expect(page.locator("#manifest-summary")).to_contain_text("Konzistencia nepotvrdená")
            pw.expect(page.locator("#manifest-nodes")).to_contain_text("lokálna integrita OK")
            page.locator('button[onclick="forceSync()"]').click()
            pw.expect(page.locator("#form-toast")).to_contain_text("zhoda manifestov nepotvrdená")
            pw.expect(page.locator("#form-toast")).to_have_class("toast error")
            browser.close()
    finally:
        server.terminate()
        try:
            server.wait(timeout=10)
        except subprocess.TimeoutExpired:
            server.kill()
            server.wait()
