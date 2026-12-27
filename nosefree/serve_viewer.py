"""Serve viewer.html locally and persist viewer adjustments to params/viewer.json.

Usage:
    python3 -m nosefree.serve_viewer
    python3 -m nosefree.serve_viewer --port 8000
"""
from __future__ import annotations

import argparse
import json
import re
from http import HTTPStatus
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

from .build_viewer import GLASSES
from .viewer_config import (
    CONFIG_PATH,
    ROOT,
    atomic_write_text,
    load_viewer_config,
    write_viewer_config,
)

VIEWER_HTML = ROOT / "viewer.html"
CONFIG_SCRIPT_RE = re.compile(
    r'(<script id="viewer-config" type="application/json">)(.*?)(</script>)',
    re.S,
)
MAX_BODY_BYTES = 64 * 1024
ALLOWED_GLASSES = [item[0] for item in GLASSES]
DEFAULT_GLASSES = ALLOWED_GLASSES[0] if ALLOWED_GLASSES else None


def sync_viewer_html_config(config: dict) -> bool:
    """Keep the embedded config in viewer.html aligned with params/viewer.json."""
    if not VIEWER_HTML.exists():
        return False
    html = VIEWER_HTML.read_text(encoding="utf-8")
    payload = json.dumps(config, ensure_ascii=False, indent=2).replace("</script", "<\\/script")
    updated, count = CONFIG_SCRIPT_RE.subn(
        lambda match: f"{match.group(1)}\n{payload}\n{match.group(3)}",
        html,
        count=1,
    )
    if count == 0:
        return False
    if updated != html:
        atomic_write_text(VIEWER_HTML, updated)
    return True


class ViewerRequestHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT), **kwargs)

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def _send_json(self, status: int, payload: dict) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path = urlparse(self.path).path
        if path != "/api/viewer-config":
            return super().do_GET()
        try:
            config = load_viewer_config(
                allowed_glasses=ALLOWED_GLASSES,
                default_glasses=DEFAULT_GLASSES,
                strict=False,
            )
            self._send_json(HTTPStatus.OK, config)
        except Exception as exc:
            self._send_json(HTTPStatus.INTERNAL_SERVER_ERROR, {"ok": False, "error": str(exc)})

    def do_POST(self):
        path = urlparse(self.path).path
        if path != "/api/viewer-config":
            self._send_json(HTTPStatus.NOT_FOUND, {"ok": False, "error": "not found"})
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            length = 0
        if length <= 0 or length > MAX_BODY_BYTES:
            self._send_json(HTTPStatus.BAD_REQUEST, {"ok": False, "error": "invalid request body size"})
            return
        try:
            raw = json.loads(self.rfile.read(length).decode("utf-8"))
            config = write_viewer_config(
                raw,
                CONFIG_PATH,
                allowed_glasses=ALLOWED_GLASSES,
                default_glasses=DEFAULT_GLASSES,
            )
            html_updated = sync_viewer_html_config(config)
            self._send_json(
                HTTPStatus.OK,
                {
                    "ok": True,
                    "config": config,
                    "file": str(CONFIG_PATH.relative_to(ROOT)),
                    "html_updated": html_updated,
                },
            )
        except (json.JSONDecodeError, UnicodeDecodeError) as exc:
            self._send_json(HTTPStatus.BAD_REQUEST, {"ok": False, "error": f"invalid JSON: {exc}"})
        except ValueError as exc:
            self._send_json(HTTPStatus.BAD_REQUEST, {"ok": False, "error": str(exc)})
        except Exception as exc:
            self._send_json(HTTPStatus.INTERNAL_SERVER_ERROR, {"ok": False, "error": str(exc)})


def main() -> None:
    parser = argparse.ArgumentParser(description="Serve viewer.html with JSON config persistence")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()
    server = ThreadingHTTPServer((args.host, args.port), ViewerRequestHandler)
    print(f"查看器: http://{args.host}:{args.port}/viewer.html")
    print(f"配置保存到: {CONFIG_PATH.relative_to(ROOT)}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
