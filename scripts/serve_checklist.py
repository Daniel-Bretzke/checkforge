#!/usr/bin/env python3
"""Lightweight local server for CheckForge with atomic JSON disk persistence."""

import argparse
import json
import os
import sys
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path


def make_handler(html_path: Path, state_path: Path):
    class CheckForgeHandler(BaseHTTPRequestHandler):
        def _send_bytes(self, code: int, content_type: str, data: bytes) -> None:
            self.send_response(code)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self) -> None:
            path = self.path.split("?", 1)[0]
            if path in ("/", "/index.html"):
                try:
                    data = html_path.read_bytes()
                    self._send_bytes(200, "text/html; charset=utf-8", data)
                except OSError as exc:
                    self._send_bytes(500, "text/plain; charset=utf-8", str(exc).encode("utf-8"))
                return

            if path == "/state":
                if state_path.exists():
                    try:
                        data = state_path.read_bytes()
                    except OSError:
                        data = b"{}"
                else:
                    data = b"{}"
                self._send_bytes(200, "application/json; charset=utf-8", data)
                return

            self._send_bytes(404, "text/plain; charset=utf-8", b"Not Found")

        def do_POST(self) -> None:
            path = self.path.split("?", 1)[0]
            if path != "/state":
                self._send_bytes(404, "text/plain; charset=utf-8", b"Not Found")
                return

            try:
                length = int(self.headers.get("Content-Length", "0"))
                raw = self.rfile.read(length)
                parsed = json.loads(raw.decode("utf-8"))
                pretty = json.dumps(parsed, ensure_ascii=False, indent=2).encode("utf-8")
                tmp_path = state_path.with_suffix(state_path.suffix + ".tmp")
                tmp_path.write_bytes(pretty)
                os.replace(tmp_path, state_path)
                self._send_bytes(200, "application/json; charset=utf-8", b'{"ok":true}')
            except Exception as exc:
                err = json.dumps({"ok": False, "error": str(exc)}).encode("utf-8")
                self._send_bytes(400, "application/json; charset=utf-8", err)

        def log_message(self, format: str, *args) -> None:
            return

    return CheckForgeHandler


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Serve a CheckForge HTML checklist with real JSON disk persistence."
    )
    parser.add_argument("html_file", help="Path to the generated checklist .html file")
    parser.add_argument("--port", type=int, default=0, help="Local port (default: auto free port)")
    parser.add_argument("--state", help="Custom path for state JSON (default: <stem>_state.json)")
    parser.add_argument("--no-open", action="store_true", help="Do not open browser automatically")
    args = parser.parse_args()

    html_path = Path(args.html_file).resolve()
    if not html_path.exists():
        print(f"Error: file not found: {html_path}", file=sys.stderr)
        sys.exit(1)

    state_path = (
        Path(args.state).resolve()
        if args.state
        else html_path.with_name(f"{html_path.stem}_state.json")
    )

    server = ThreadingHTTPServer(("127.0.0.1", args.port), make_handler(html_path, state_path))
    actual_port = server.server_address[1]
    url = f"http://127.0.0.1:{actual_port}/"

    print(f"CheckForge server running at {url}")
    print(f"State file: {state_path}")
    print("Press Ctrl+C to stop.")

    if not args.no_open:
        webbrowser.open(url)

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nServer stopped.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
