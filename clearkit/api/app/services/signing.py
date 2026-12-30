"""回执 HMAC-SHA256 验签。签名头格式：sha256=<hex>。"""
from __future__ import annotations

import hashlib
import hmac

from app.config import settings


def verify_signature(raw_body: bytes, signature: str) -> bool:
    if not signature or not signature.startswith("sha256="):
        return False
    expected = "sha256=" + hmac.new(
        settings.callback_secret.encode("utf-8"), raw_body, hashlib.sha256
    ).hexdigest()
    return hmac.compare_digest(expected, signature)
