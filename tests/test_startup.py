from unittest.mock import MagicMock
from sqlalchemy.exc import OperationalError
from app import startup


def test_wait_recovers(monkeypatch):
    engine = MagicMock()
    engine.connect.side_effect = [OperationalError("SELECT 1", {}, Exception()), MagicMock()]
    monkeypatch.setattr(startup, "get_engine", lambda: engine)
    monkeypatch.setattr(startup.time, "sleep", lambda _: None)
    startup.wait_for_db(timeout=5)
    assert engine.connect.call_count == 2
