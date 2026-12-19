#!/usr/bin/env python3
"""Lightweight local server for CheckForge with atomic JSON disk persistence."""

import argparse
import base64
import json
import os
import random
import re
import sys
import time
import urllib.parse
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

MIME_BY_EXT = {
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".webp": "image/webp",
    ".gif": "image/gif",
}


def make_handler(html_path: Path, state_path: Path, assets_dir: Path):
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

            if path.startswith("/assets/"):
                file_name = Path(urllib.parse.unquote(path[len("/assets/"):])).name
                target = assets_dir / file_name
                if not target.exists():
                    self._send_bytes(404, "text/plain; charset=utf-8", b"Not Found")
                    return
                mime = MIME_BY_EXT.get(target.suffix.lower(), "application/octet-stream")
                self._send_bytes(200, mime, target.read_bytes())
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
            if path == "/upload":
                try:
                    length = int(self.headers.get("Content-Length", "0"))
                    body = json.loads(self.rfile.read(length).decode("utf-8"))
                    data_url = str(body.get("dataUrl", ""))
                    m = re.match(r"^data:image/([a-zA-Z0-9+.-]+);base64,(.+)$", data_url)
                    if not m:
                        raise ValueError("Invalid image dataUrl")
                    ext = m.group(1).lower().replace("jpeg", "jpg")
                    if ext not in ("png", "jpg", "webp", "gif"):
                        ext = "png"
                    safe_item = re.sub(r"[^a-zA-Z0-9_-]", "", str(body.get("itemId", "item"))) or "item"
                    file_name = f"{safe_item}_{int(time.time() * 1000)}_{random.randint(0, 999)}.{ext}"
                    assets_dir.mkdir(parents=True, exist_ok=True)
                    target = assets_dir / file_name
                    target.write_bytes(base64.b64decode(m.group(2)))
                    resp = json.dumps({
                        "ok": True,
                        "url": f"/assets/{urllib.parse.quote(file_name)}",
                        "name": body.get("name") or file_name,
                        "filePath": str(target),
                    }).encode("utf-8")
                    self._send_bytes(200, "application/json; charset=utf-8", resp)
                except Exception as exc:
                    err = json.dumps({"ok": False, "error": str(exc)}).encode("utf-8")
                    self._send_bytes(400, "application/json; charset=utf-8", err)
                return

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
    assets_dir = state_path.parent / f"{html_path.stem}_assets"

    server = ThreadingHTTPServer(("127.0.0.1", args.port), make_handler(html_path, state_path, assets_dir))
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
