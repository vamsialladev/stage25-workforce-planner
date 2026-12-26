from __future__ import annotations

import threading
from contextlib import contextmanager


@contextmanager
def running(db):
    """The real server on a free port. Everything it opened is closed at the end."""
    from meridian.web import server
    s = server.make_server(db)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    try:
        yield s
    finally:
        s.shutdown()
        s.server_close()
        s.RequestHandlerClass.app.db.close()
