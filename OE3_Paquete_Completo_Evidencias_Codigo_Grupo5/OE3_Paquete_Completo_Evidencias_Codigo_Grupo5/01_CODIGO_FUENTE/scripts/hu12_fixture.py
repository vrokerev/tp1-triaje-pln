"""Explicit EXTERNAL PROVIDER DOUBLE using actual loopback HTTP; never cloud evidence."""

import json
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import httpx
from app.inference import prompt


def normalization_output(text):
    """HU-13 explicit provider simulations. No model or genuine news evaluation."""
    # HU-15 fixtures are external HTTP doubles used in isolated tests, not a model.
    score_cases = {
        "HU15_ZERO": ("HIGH", 0),
        "HU15_ONE": ("HIGH", 1),
        "HU15_75": ("MEDIUM", 75),
        "HU15_99": ("LOW", 99),
        "HU15_100": ("LOW", 100),
    }
    for token, (level, score) in score_cases.items():
        if token in text:
            return json.dumps(
                {
                    "priority_level": level,
                    "priority_score": score,
                    "indicators": [
                        {
                            "indicator_type": "CONTROLLED_TEST_SIGNAL",
                            "severity": "MEDIUM",
                            "evidence_text": text[:80],
                        }
                    ],
                    "explanation": "RESPUESTA CONTROLADA HU-15. Material ficticio, sin inferencia real. Requiere revisión humana.",
                },
                ensure_ascii=False,
            )
    markers = [
        "HU13_HIGH",
        "HU13_MEDIUM",
        "HU13_LOW",
        "HU13_EMPTY",
        "HU13_SCORE_BAD",
        "HU13_PRIORITY_BAD",
        "HU13_MISSING",
        "HU13_NOT_JSON",
        "HU13_TYPES",
        "HU13_MALICIOUS",
    ]
    marker = next((item for item in markers if item in text), None)
    if marker is None:
        return None
    if marker == "HU13_NOT_JSON":
        return "RESPUESTA CONTROLADA HU-13 que no es JSON."
    level = (
        "MEDIUM"
        if marker == "HU13_MEDIUM"
        else "LOW"
        if marker in ("HU13_LOW", "HU13_EMPTY")
        else "HIGH"
    )
    value = {
        "priority_level": level,
        "priority_score": 50 if level == "MEDIUM" else 0 if level == "LOW" else 83,
        "indicators": [
            {
                "indicator_type": "CONTROLLED_TEST_SIGNAL",
                "severity": "MEDIUM",
                "evidence_text": text[:80],
            }
        ],
        "explanation": "RESPUESTA CONTROLADA HU-13. Ejemplo ficticio para probar el contrato, no una inferencia real. Requiere revisión humana.",
    }
    if marker == "HU13_EMPTY":
        value["indicators"] = []
    if marker == "HU13_SCORE_BAD":
        value["priority_score"] = 101
    if marker == "HU13_PRIORITY_BAD":
        value["priority_level"] = "URGENT"
    if marker == "HU13_MISSING":
        del value["explanation"]
    if marker == "HU13_TYPES":
        value["priority_score"] = "83"
    if marker == "HU13_MALICIOUS":
        value["explanation"] = (
            '<img src=x onerror="window.hu13Executed=true"> CONTROLADO: texto no confiable, sin ejecución.'
        )
    if "explanation" in value:
        value["explanation"] += " Requiere revisión humana."
    return json.dumps(value, ensure_ascii=False)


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
            extensions=request.extensions,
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
                if fixture.payload is None:
                    controlled = normalization_output(
                        json.loads(body["messages"][1]["content"][len(prompt.TASK) :])[
                            "untrusted_content"
                        ]
                    )
                    if controlled is not None:
                        payload["choices"][0]["message"]["content"] = controlled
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
