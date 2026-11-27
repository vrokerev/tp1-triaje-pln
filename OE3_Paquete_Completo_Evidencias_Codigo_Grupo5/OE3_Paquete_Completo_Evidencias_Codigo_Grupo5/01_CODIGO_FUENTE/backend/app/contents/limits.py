"""Límite de transporte solo para el POST HU-07, también sin Content-Length."""

import asyncio
import threading
import time

from starlette.responses import JSONResponse

MAX_BODY_BYTES = 1_500_000


class TextBodyLimitMiddleware:
    def __init__(self, app, file_max_bytes=10 * 1024 * 1024):
        self.app = app
        self.file_max_bytes = file_max_bytes
        self.slots = threading.BoundedSemaphore(2)

    async def __call__(self, scope, receive, send):
        is_file = (
            scope["type"] == "http"
            and scope.get("method") == "POST"
            and scope["path"] == "/api/v1/contents/file"
        )
        if is_file:
            if not self.slots.acquire(blocking=False):
                return await JSONResponse(
                    {"detail": "Carga ocupada; reintente conservando la selección"}, status_code=503
                )(scope, receive, send)
            try:
                return await self.bounded(scope, receive, send, self.file_max_bytes + 65536)
            finally:
                self.slots.release()
        if (
            scope["type"] != "http"
            or scope["method"] != "POST"
            or scope["path"]
            not in {"/api/v1/contents/text", "/api/v1/contents/url", "/api/v1/contents/url/extract"}
        ):
            return await self.app(scope, receive, send)
        return await self.bounded(scope, receive, send, MAX_BODY_BYTES)

    async def bounded(self, scope, receive, send, limit):
        headers = dict(scope.get("headers", []))
        try:
            declared = int(headers.get(b"content-length", b"0"))
        except ValueError:
            return await JSONResponse({"detail": "Tamaño de solicitud inválido"}, status_code=400)(
                scope, receive, send
            )
        if declared < 0 or declared > limit:
            return await self.too_large(scope, receive, send)
        body = bytearray()
        deadline = time.monotonic() + 30
        while True:
            try:
                message = await asyncio.wait_for(
                    receive(), timeout=max(0, deadline - time.monotonic())
                )
            except TimeoutError:
                return await JSONResponse(
                    {"detail": "Se agotó el tiempo de carga"}, status_code=408
                )(scope, receive, send)
            if message["type"] == "http.disconnect":
                return
            chunk = message.get("body", b"")
            if len(body) + len(chunk) > limit:
                return await self.too_large(scope, receive, send)
            body.extend(chunk)
            if not message.get("more_body", False):
                break
        delivered = False

        async def replay_receive():
            nonlocal delivered
            if delivered:
                return await receive()
            delivered = True
            return {"type": "http.request", "body": bytes(body), "more_body": False}

        await self.app(scope, replay_receive, send)

    @staticmethod
    async def too_large(scope, receive, send):
        return await JSONResponse(
            {"detail": "La solicitud supera el tamaño permitido"},
            status_code=413,
            headers={"Cache-Control": "no-store"},
        )(scope, receive, send)
