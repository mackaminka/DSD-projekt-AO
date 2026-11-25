"""Collect all six Swarm service streams on the manager into the systemd journal."""
import subprocess
import threading
import time

SERVICES = [f"branchdesk_node{i}{suffix}" for i in range(1,4) for suffix in ("","-db")]


def follow(service):
    while True:
        print(f"Collector connecting: {service}", flush=True)
        try:
            result = subprocess.run(["docker","service","logs","--timestamps","--since","1h","--tail","1000","--follow",service],check=False)
            print(f"Collector reconnect: {service}, code={result.returncode}",flush=True)
        except OSError as exc:
            print(f"Collector failed: {service}: {exc}",flush=True)
        time.sleep(10)


if __name__ == "__main__":
    threads = [threading.Thread(target=follow,args=(s,),daemon=True) for s in SERVICES]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
