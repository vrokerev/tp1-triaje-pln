"""Short-lived server proof binds automatic provenance to user, URL and recovered text."""

import hashlib
import hmac
import re
import secrets
import time


class ExtractionReceipts:
    def __init__(self, secret=None):
        self.secret = secret or secrets.token_bytes(32)

    def _signature(self, user_id, url, text, issued):
        values = [str(user_id), url, text, str(issued)]
        payload = b"".join(hashlib.sha256(value.encode()).digest() for value in values)
        return hmac.new(self.secret, payload, hashlib.sha256).hexdigest()

    def issue(self, user_id, url, text):
        issued = int(time.time())
        return f"{issued}.{self._signature(user_id, url, text, issued)}"

    def verify(self, receipt, user_id, url, text):
        try:
            if not isinstance(receipt, str) or not re.fullmatch(
                r"[0-9]{1,12}\.[a-f0-9]{64}", receipt
            ):
                return False
            issued, signature = receipt.split(".")
            age = time.time() - int(issued)
            return 0 <= age <= 600 and hmac.compare_digest(
                signature, self._signature(user_id, url, text, int(issued))
            )
        except (AttributeError, ValueError):
            return False
