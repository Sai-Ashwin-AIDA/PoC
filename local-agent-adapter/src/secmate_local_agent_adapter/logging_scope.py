"""Context-scoped transport suppression; no secret registry or global log disable."""

from contextlib import contextmanager
from contextvars import ContextVar
import logging

_active = ContextVar("secmate_local_native_transport",default=False)


class _Filter(logging.Filter):
    def filter(self,record):
        return not _active.get()


_filter = _Filter()


@contextmanager
def scoped_transport_logging():
    for name in ("httpx","httpcore.connection","httpcore.http11","httpcore.http2",
                 "httpcore.proxy","httpcore.socks"):
        logger = logging.getLogger(name)
        if _filter not in logger.filters:
            logger.addFilter(_filter)
    token = _active.set(True)
    try:
        yield
    finally:
        _active.reset(token)
