"""Explicit EXTERNAL PROVIDER DOUBLE using actual loopback HTTP; never cloud evidence."""

import json
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import httpx


class LoopbackTransport(httpx.AsyncBaseTransport):
    def __init__(self, port):
        self.port = port
        self.inner = httpx.AsyncHTTPTransport(retries=0)

    async def handle_async_request(self, request):
        # Only transport-level redirect inside test factory, not a production endpoint option.
        local = httpx.Request(
            request.method,
            f"http://127.0.0.1:{self.port}{request.url.raw_path.decode()}",
            headers=request.headers,
            content=await request.aread(),
        )
        return await self.inner.handle_async_request(local)

    async def aclose(self):
        await self.inner.aclose()


class ProviderServer:
    def __init__(self):
        self.calls = []
        self.status = 200
        self.delay = 0
        self.payload = None
        self.lock = threading.Lock()

    def __enter__(self):
        fixture = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass  # No bodies, credentials or request headers in logs.

            def do_POST(self):
                body = json.loads(self.rfile.read(int(self.headers["content-length"])))
                with fixture.lock:
                    fixture.calls.append(
                        {
                            "path": self.path,
                            "body": body,
                            "has_cookie": "cookie" in self.headers,
                            "authorization": self.headers.get("authorization"),
                        }
                    )
                text = body["messages"][1]["content"]
                time.sleep(fixture.delay or (1.3 if "HU12_SLOW" in text else 0.03))
                status = 503 if "HU12_FAIL" in text else fixture.status
                payload = (
                    fixture.payload
                    if fixture.payload is not None
                    else {
                        "id": "controlled-reply",
                        "model": "Phi-4-mini-instruct",
                        "choices": [
                            {
                                "finish_reason": "stop",
                                "message": {
                                    "role": "assistant",
                                    "content": "RESPUESTA CONTROLADA HU-12. No es inferencia real. Requiere revisión humana.",
                                },
                            }
                        ],
                        "usage": {
                            "prompt_tokens": 42,
                            "completion_tokens": 12,
                            "total_tokens": 54,
                        },
                    }
                )
                try:
                    self.send_response(status)
                    self.send_header("Content-Type", "application/json")
                    self.send_header("x-request-id", "controlled-request-id")
                    self.end_headers()
                    self.wfile.write(json.dumps(payload).encode())
                except (BrokenPipeError, ConnectionResetError):
                    pass

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        return self

    @property
    def port(self):
        return self.server.server_port

    def __exit__(self, *args):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=3)
