"""Serve the static docs/ web analyzer locally and open it in the default browser."""

from __future__ import annotations

import argparse
import functools
import http.server
import socketserver
import threading
import webbrowser
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
DOCS_DIR = ROOT / "docs"


def main() -> None:
    parser = argparse.ArgumentParser(description="Launch the local NF-A12x25 Interactive Web Analyzer")
    parser.add_argument("--port", type=int, default=8000, help="HTTP port to bind (default: 8000)")
    parser.add_argument("--no-browser", action="store_true", help="Do not automatically open a browser tab")
    args = parser.parse_args()

    if not DOCS_DIR.exists():
        raise FileNotFoundError(f"Missing docs directory: {DOCS_DIR}")

    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(DOCS_DIR))

    class ReusableTCPServer(socketserver.TCPServer):
        allow_reuse_address = True

    with ReusableTCPServer(("127.0.0.1", args.port), handler) as httpd:
        url = f"http://127.0.0.1:{args.port}"
        print(f"Serving docs/ at {url} (Press Ctrl+C to stop)")
        if not args.no_browser:
            threading.Timer(0.4, lambda: webbrowser.open(url)).start()
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\nStopped local web server.")


if __name__ == "__main__":
    main()
