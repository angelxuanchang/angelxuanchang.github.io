"""Serve a directory over HTTP on a background thread, or pass a URL through."""
import functools
import http.server
import threading


class _Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def serve(target):
    """Return a base URL for target: a URL is returned as-is; a directory is
    served on a free localhost port for the life of the process."""
    if target.startswith("http"):
        return target.rstrip("/")
    handler = functools.partial(_Quiet, directory=target)
    httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return f"http://127.0.0.1:{httpd.server_address[1]}"
