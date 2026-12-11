"""Keeps the bot's recent warnings and errors in memory for the admin command /errors."""
import logging
import time
from collections import deque

RECENT: deque = deque(maxlen=500)  # (time, level, logger, message)
_SKIP = ("httpx", "aiohttp.access", "uvicorn.access")


class _Capture(logging.Handler):
    def emit(self, record: logging.LogRecord) -> None:
        if record.name.startswith(_SKIP):
            return
        try:
            msg = record.getMessage()
            if record.exc_info and record.exc_info[1] is not None:
                msg += f" | {type(record.exc_info[1]).__name__}: {record.exc_info[1]}"
            RECENT.append((time.time(), record.levelname, record.name, msg[:400]))
        except Exception:
            pass


_installed = False


def install() -> None:
    global _installed
    if not _installed:
        h = _Capture(level=logging.WARNING)
        logging.getLogger().addHandler(h)
        _installed = True


def last(hours: int = 24) -> list:
    since = time.time() - hours * 3600
    return [r for r in RECENT if r[0] >= since]
