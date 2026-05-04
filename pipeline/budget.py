"""Global token budget tracker shared across all agents."""

import threading

_lock = threading.Lock()
_used: int = 0
_limit: int = 0  # 0 = no limit


def configure(limit: int) -> None:
    global _limit
    with _lock:
        _limit = limit


def add(tokens: int) -> None:
    global _used
    with _lock:
        _used += tokens


def used() -> int:
    with _lock:
        return _used


def limit() -> int:
    with _lock:
        return _limit


def is_exceeded() -> bool:
    with _lock:
        return _limit > 0 and _used >= _limit


def status() -> str:
    with _lock:
        if _limit > 0:
            return f"{_used}/{_limit} tokenů"
        return f"{_used} tokenů"
