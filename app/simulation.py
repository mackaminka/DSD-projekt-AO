from threading import Lock


_state_lock = Lock()
_network_isolated = False


def is_network_isolated() -> bool:
    """Return whether this API node is in simulated network isolation mode."""
    with _state_lock:
        return _network_isolated


def set_network_isolated(enabled: bool) -> bool:
    """Enable/disable simulated network isolation for this API process."""
    global _network_isolated
    with _state_lock:
        _network_isolated = enabled
        return _network_isolated
