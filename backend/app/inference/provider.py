"""Microsoft Foundry OpenAI-compatible v1 transport; no editorial normalization."""

import asyncio
import json
import re
import time
from dataclasses import dataclass

import httpx


@dataclass
class Reply:
    output: str
    metadata: dict
    error: str | None = None


class ProviderFailure(Exception):
    def __init__(self, code, metadata=None):
        self.code = code
        self.metadata = metadata
        super().__init__(code)


def label(value, maximum=120):
    return (
        value
        if isinstance(value, str)
        and re.fullmatch(r"[A-Za-z0-9_./:-]{1," + str(maximum) + r"}", value)
        else None
    )


class FoundryAdapter:
    mode = "MICROSOFT_FOUNDRY"

    def __init__(self, settings, *, transport=None):
        self.settings = settings
        # Injection is internal to explicit isolated test factories, never an HTTP input.
        self.transport = transport

    @property
    def ready(self):
        s = self.settings
        return bool(
            s.foundry_endpoint
            and s.foundry_api_key
            and s.foundry_deployment
            and s.foundry_consumption_approved
            and s.foundry_context_tokens
            and s.foundry_deployment_max_output_tokens
            and s.foundry_max_output_tokens <= s.foundry_deployment_max_output_tokens
        )

    def budget_error(self):
        if self.mode != "MICROSOFT_FOUNDRY" or self.transport is not None:
            return None
        from app.inference.real_budget import budget_error

        return budget_error(self.settings)

    async def infer(self, messages):
        if not self.ready:
            raise ProviderFailure("NOT_CONFIGURED")
        s = self.settings
        attempt_id = None
        if self.mode == "MICROSOFT_FOUNDRY" and self.transport is None:
            from app.inference.real_budget import reserve

            attempt_id = reserve(s)
        secret = s.foundry_api_key.get_secret_value()
        body = {
            "model": s.foundry_deployment,
            "messages": messages,
            "max_tokens": s.foundry_max_output_tokens,
            "stream": False,
        }
        start = time.monotonic()
        try:
            async with asyncio.timeout(s.foundry_timeout_seconds):
                async with httpx.AsyncClient(
                    transport=self.transport() if callable(self.transport) else self.transport,
                    timeout=s.foundry_timeout_seconds,
                    follow_redirects=False,
                    trust_env=False,
                ) as client:
                    async with client.stream(
                        "POST",
                        s.foundry_endpoint.get_secret_value().rstrip("/") + "/chat/completions",
                        json=body,
                        headers={"Authorization": "Bearer " + secret, "Accept": "application/json"},
                    ) as response:
                        if response.status_code != 200:
                            code = (
                                "PROVIDER_AUTH"
                                if response.status_code in (401, 403)
                                else "PROVIDER_RATE_LIMIT"
                                if response.status_code == 429
                                else "PROVIDER_UNAVAILABLE"
                                if response.status_code >= 500
                                else "PROVIDER_REJECTED"
                            )
                            identifier = label(
                                response.headers.get("x-request-id")
                                or response.headers.get("apim-request-id")
                            )
                            if identifier:
                                identifier = identifier.replace(secret, "REDACTED")
                            raise ProviderFailure(
                                code,
                                {
                                    "provider_mode": self.mode,
                                    "request_id": identifier,
                                    "http_status": response.status_code,
                                    "duration_ms": round((time.monotonic() - start) * 1000),
                                },
                            )
                        if response.headers.get("content-encoding", "identity") != "identity":
                            raise ProviderFailure("INVALID_RESPONSE")
                        raw = bytearray()
                        async for chunk in response.aiter_raw():
                            raw.extend(chunk)
                            if len(raw) > 262144:
                                raise ProviderFailure("INVALID_RESPONSE")
                        request_id = label(
                            response.headers.get("x-request-id")
                            or response.headers.get("apim-request-id")
                        )
            payload = json.loads(raw)
            choice = payload["choices"][0]
            message = choice["message"]
            output = message["content"]
            if (
                message.get("role") != "assistant"
                or not isinstance(output, str)
                or not output.strip()
                or len(output) > 64000
                or "\x00" in output
            ):
                raise ProviderFailure("INVALID_RESPONSE")
            output.encode("utf-8")
            output = output.replace(secret, "[REDACTED]")
            if not label(payload.get("model")):
                raise ProviderFailure("INVALID_RESPONSE")
            usage = payload.get("usage") or {}
            metadata = {
                "provider_mode": self.mode,
                "response_model": label(payload["model"].replace(secret, "REDACTED")),
                "request_id": request_id,
                "response_id": label(payload.get("id")),
                "finish_reason": label(choice.get("finish_reason")),
                "duration_ms": round((time.monotonic() - start) * 1000),
                "usage": {
                    key: usage[key]
                    for key in ("prompt_tokens", "completion_tokens", "total_tokens")
                    if isinstance(usage, dict) and type(usage.get(key)) is int and usage[key] >= 0
                },
            }
            if attempt_id:
                metadata["budget_attempt_id"] = attempt_id
                metadata["http_status"] = 200
            # Only whitelist metadata is stored. Provider error bodies/headers are never forwarded.
            metadata = json.loads(json.dumps(metadata).replace(secret, "[REDACTED]"))
            return Reply(
                output,
                metadata,
                None if choice.get("finish_reason") == "stop" else "INCOMPLETE_RESPONSE",
            )
        except (TimeoutError, httpx.TimeoutException):
            raise ProviderFailure("PROVIDER_TIMEOUT") from None
        except httpx.HTTPError:
            raise ProviderFailure("PROVIDER_NETWORK") from None
        except (ValueError, TypeError, KeyError, IndexError, UnicodeError):
            raise ProviderFailure("INVALID_RESPONSE") from None
