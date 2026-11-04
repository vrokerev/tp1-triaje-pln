"""Límite de transporte solo para el POST HU-07, también sin Content-Length."""

from starlette.responses import JSONResponse

MAX_BODY_BYTES = 1_500_000


class TextBodyLimitMiddleware:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if (
            scope["type"] != "http"
            or scope["method"] != "POST"
            or scope["path"]
            not in {"/api/v1/contents/text", "/api/v1/contents/url", "/api/v1/contents/url/extract"}
        ):
            return await self.app(scope, receive, send)
        headers = dict(scope.get("headers", []))
        try:
            declared = int(headers.get(b"content-length", b"0"))
        except ValueError:
            return await JSONResponse({"detail": "Tamaño de solicitud inválido"}, status_code=400)(
                scope, receive, send
            )
        if declared > MAX_BODY_BYTES:
            return await self.too_large(scope, receive, send)
        body = bytearray()
        while True:
            message = await receive()
            if message["type"] == "http.disconnect":
                return
            chunk = message.get("body", b"")
            if len(body) + len(chunk) > MAX_BODY_BYTES:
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
