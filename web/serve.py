"""Serve Signal locally and adapt its JSON requests to the existing news agent."""

import argparse
import json
import logging
import mimetypes
import sys
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Lock
from urllib.parse import urlsplit

WEB_ROOT = Path(__file__).resolve().parent
PROJECT_ROOT = WEB_ROOT.parent
MAX_BODY_BYTES = 8_192
PUBLIC_FILES = {
    "/": "index.html",
    "/index.html": "index.html",
    "/app.js": "app.js",
    "/styles.css": "styles.css",
    "/assets/orbit.jpg": "assets/orbit.jpg",
    "/assets/editorial.jpg": "assets/editorial.jpg",
}
agent_lock = Lock()
logger = logging.getLogger(__name__)


def fetch_news(query: str) -> dict:
    # The CLI modules use sibling imports, so give them the same import path here.
    source = str(PROJECT_ROOT / "src" / "quick_multi_agent")
    if source not in sys.path:
        sys.path.insert(0, source)

    from dotenv import load_dotenv
    from langchain_core.messages import HumanMessage

    load_dotenv(PROJECT_ROOT / ".env")
    from news_agent import invoke
    from news_validation import validate_news_json

    response = invoke(HumanMessage(content=query))
    briefing = validate_news_json(response["structured_response"].model_dump_json())
    return briefing.model_dump(mode="json")


class SignalHandler(BaseHTTPRequestHandler):
    def write_response(self, status: int, content_type: str, body: bytes) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Content-Type-Options", "nosniff")
        if content_type.startswith("application/json"):
            self.send_header("Cache-Control", "no-store")
        self.end_headers()
        try:
            self.wfile.write(body)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def write_json(self, status: int, payload: dict) -> None:
        self.write_response(status, "application/json; charset=utf-8", json.dumps(payload).encode())

    def local_request(self) -> bool:
        port = self.server.server_port
        allowed_hosts = {f"127.0.0.1:{port}", f"localhost:{port}"}
        host = self.headers.get("Host")
        origin = self.headers.get("Origin")
        return host in allowed_hosts and (origin is None or origin == f"http://{host}")

    def do_GET(self) -> None:
        if not self.local_request():
            self.write_json(HTTPStatus.FORBIDDEN, {"error": "Open Signal on localhost."})
            return
        path = urlsplit(self.path).path
        if path == "/api/news":
            self.write_json(HTTPStatus.OK, {"available": True})
            return
        filename = PUBLIC_FILES.get(path)
        if not filename:
            self.write_json(HTTPStatus.NOT_FOUND, {"error": "Page not found."})
            return
        content_type = mimetypes.guess_type(filename)[0] or "application/octet-stream"
        self.write_response(HTTPStatus.OK, content_type, (WEB_ROOT / filename).read_bytes())

    def do_POST(self) -> None:
        if not self.local_request():
            self.write_json(HTTPStatus.FORBIDDEN, {"error": "Open Signal on localhost."})
            return
        if urlsplit(self.path).path != "/api/news":
            self.write_json(HTTPStatus.NOT_FOUND, {"error": "Endpoint not found."})
            return
        if self.headers.get_content_type() != "application/json":
            self.write_json(HTTPStatus.UNSUPPORTED_MEDIA_TYPE, {"error": "Send a JSON request."})
            return
        try:
            length = int(self.headers.get("Content-Length", ""))
        except ValueError:
            length = 0
        if not 0 < length <= MAX_BODY_BYTES:
            self.write_json(HTTPStatus.BAD_REQUEST, {"error": "Missing or oversized request body."})
            return
        try:
            payload = json.loads(self.rfile.read(length))
            query = payload.get("query") if isinstance(payload, dict) else None
            if not isinstance(query, str) or not 1 <= len(query.strip()) <= 500:
                raise ValueError
        except (ValueError, UnicodeError):
            self.write_json(HTTPStatus.BAD_REQUEST, {"error": "Enter a question of 1 to 500 characters."})
            return
        if not agent_lock.acquire(blocking=False):
            self.write_json(HTTPStatus.SERVICE_UNAVAILABLE, {"error": "The news agent is still working on another briefing. Try again shortly."})
            return
        try:
            news = fetch_news(query.strip())
        except Exception as exc:
            logger.error("News agent request failed (%s).", type(exc).__name__)
            self.write_json(HTTPStatus.BAD_GATEWAY, {
                "error": "The agent couldn’t return a valid briefing. Check the model and Tavily configuration and try again."
            })
        else:
            self.write_json(HTTPStatus.OK, news)
        finally:
            agent_lock.release()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    with ThreadingHTTPServer(("127.0.0.1", args.port), SignalHandler) as server:
        print(f"Signal is available at http://127.0.0.1:{server.server_port}", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
