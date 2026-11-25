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
            browser.close()
    finally:
        server.terminate()
        try:
            server.wait(timeout=10)
        except subprocess.TimeoutExpired:
            server.kill()
            server.wait()
