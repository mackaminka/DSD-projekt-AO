"""Optional shared secret for replica-to-replica mutations (trusted lab tailnet)."""
import hmac
import os
from pathlib import Path


def sync_token() -> str:
    path = os.getenv("SYNC_TOKEN_FILE")
    if path:
        token = Path(path).read_text(encoding="utf-8").strip()
        if not token:
            raise RuntimeError("Configured SYNC_TOKEN_FILE is empty")
        return token
    return os.getenv("SYNC_TOKEN", "")


def sync_headers() -> dict[str, str]:
    token = sync_token()
    return {"X-BranchDesk-Sync": token} if token else {}


def accepts_sync_token(provided: str | None) -> bool:
    expected = sync_token()
    return not expected or hmac.compare_digest(expected.encode(), (provided or "").encode())
