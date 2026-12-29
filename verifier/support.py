"""verifier 共用的构造器、独立 HMAC oracle 与模拟器管理调用。"""
from __future__ import annotations

import datetime as dt
import hashlib
import hmac
import json
import os
import secrets
from typing import Any

import httpx

PLATFORM_URL = os.environ.get("CLEARKIT_PLATFORM_URL", "http://127.0.0.1:8228").rstrip("/")
SECRET = os.environ.get("CLEARKIT_CALLBACK_SECRET", "clearkit-sandbox-secret")
NOW_TEXT = "2026-12-27T10:00:00Z"
NOW_DT = dt.datetime(2026, 12, 27, 10, 0, tzinfo=dt.timezone.utc)
BUSINESS_DATE = "2026-12-27"
REGION_EAST = "EAST"
REGION_SOUTH = "SOUTH"
HS_RATE_3 = "HS-0002"
HS_ZERO = "HS-0001"


def now_text(seconds: int = 0) -> str:
    value = NOW_DT + dt.timedelta(seconds=seconds)
    return value.isoformat().replace("+00:00", "Z")


def clock_headers(seconds: int = 0) -> dict[str, str]:
    return {"X-ClearKit-Now": now_text(seconds)}


def sign_bytes(raw: bytes, secret: str | None = None) -> str:
    key = (secret if secret is not None else SECRET).encode("utf-8")
    return "sha256=" + hmac.new(key, raw, hashlib.sha256).hexdigest()


def callback_payload(
    declaration_no: str,
    *,
    version: int,
    status: str,
    declared_value_cents: int,
    tax_cents: int = 0,
    event_id: str | None = None,
    nonce: str | None = None,
    timestamp: str = NOW_TEXT,
    business_date: str = BUSINESS_DATE,
    supplement_due_at: str | None = None,
) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "event_id": event_id or f"EVT-{declaration_no[-12:]}-V{version}-{secrets.token_hex(4)}",
        "declaration_no": declaration_no,
        "version": version,
        "status": status,
        "declared_value_cents": declared_value_cents,
        "tax_cents": tax_cents,
        "timestamp": timestamp,
        "nonce": nonce or f"NONCE-{secrets.token_hex(8)}",
        "business_date": business_date,
    }
    if supplement_due_at is not None:
        payload["supplement_due_at"] = supplement_due_at
    return payload


def encode_payload(payload: dict[str, Any]) -> bytes:
    return json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode(
        "utf-8"
    )


async def send_callback(
    client: httpx.AsyncClient,
    declaration_no: str,
    *,
    version: int,
    status: str,
    declared_value_cents: int,
    tax_cents: int = 0,
    event_id: str | None = None,
    nonce: str | None = None,
    timestamp: str = NOW_TEXT,
    business_date: str = BUSINESS_DATE,
    supplement_due_at: str | None = None,
    tamper: bool = False,
    signature: str | None = None,
    now_seconds: int = 0,
    raw_body: bytes | None = None,
) -> httpx.Response:
    payload = callback_payload(
        declaration_no,
        version=version,
        status=status,
        declared_value_cents=declared_value_cents,
        tax_cents=tax_cents,
        event_id=event_id,
        nonce=nonce,
        timestamp=timestamp,
        business_date=business_date,
        supplement_due_at=supplement_due_at,
    )
    raw = raw_body if raw_body is not None else encode_payload(payload)
    sig = signature if signature is not None else sign_bytes(raw)
    if tamper:
        tampered = dict(payload)
        tampered["tax_cents"] = int(tampered["tax_cents"]) + 1
        raw = encode_payload(tampered)
    headers = {
        "Content-Type": "application/json",
        "X-ClearKit-Signature": sig,
        "X-ClearKit-Now": now_text(now_seconds),
    }
    return await client.post("/api/v1/callbacks/customs", content=raw, headers=headers)


async def create_declaration(
    client: httpx.AsyncClient,
    submission_no: str,
    *,
    value_cents: int = 200_000,
    region: str = REGION_EAST,
    hs_code: str = HS_ZERO,
    submit: bool = True,
    now_seconds: int = 0,
    business_date: str = BUSINESS_DATE,
    order_no: str | None = None,
) -> httpx.Response:
    body = {
        "submission_no": submission_no,
        "order_no": order_no or f"ORD-{submission_no}",
        "destination_region_code": region,
        "hs_code": hs_code,
        "declared_value_cents": value_cents,
        "business_date": business_date,
        "submit": submit,
    }
    return await client.post(
        "/api/v1/declarations",
        json=body,
        headers=clock_headers(now_seconds),
    )


async def must_create(client: httpx.AsyncClient, submission_no: str, **kwargs: Any) -> dict[str, Any]:
    response = await create_declaration(client, submission_no, **kwargs)
    assert response.status_code == 201, response.text
    data = response.json()
    assert data["piece_count"] == len(data["declarations"])
    return data


async def get_declaration(client: httpx.AsyncClient, declaration_no: str) -> dict[str, Any]:
    response = await client.get(f"/api/v1/declarations/{declaration_no}")
    assert response.status_code == 200, response.text
    return response.json()


async def simulator_reset() -> None:
    async with httpx.AsyncClient(base_url=PLATFORM_URL, timeout=10) as admin:
        response = await admin.post("/__admin/reset")
        assert response.status_code == 200


async def simulator_mode(mode: str, **kwargs: Any) -> None:
    async with httpx.AsyncClient(base_url=PLATFORM_URL, timeout=10) as admin:
        response = await admin.post("/__admin/mode", json={"mode": mode, **kwargs})
        assert response.status_code == 200, response.text


async def simulator_script(steps: list[dict[str, Any]]) -> None:
    async with httpx.AsyncClient(base_url=PLATFORM_URL, timeout=10) as admin:
        response = await admin.post("/__admin/script", json={"steps": steps})
        assert response.status_code == 200, response.text


async def simulator_stats() -> dict[str, Any]:
    async with httpx.AsyncClient(base_url=PLATFORM_URL, timeout=10) as admin:
        response = await admin.get("/__admin/stats")
        assert response.status_code == 200, response.text
        return response.json()


async def simulator_receipt(declaration_no: str, **updates: Any) -> dict[str, Any]:
    async with httpx.AsyncClient(base_url=PLATFORM_URL, timeout=10) as admin:
        response = await admin.post(f"/__admin/receipts/{declaration_no}", json=updates)
        assert response.status_code == 200, response.text
        return response.json()


def assert_business_error(response: httpx.Response, expected_status: int) -> dict[str, Any]:
    """只约束公开错误包、中文 message 与 HTTP 状态，不绑定未成文的 detail.code。"""
    assert response.status_code == expected_status, response.text
    detail = response.json().get("detail")
    assert isinstance(detail, dict), response.text
    code = detail.get("code")
    message = detail.get("message")
    assert isinstance(code, str) and code.strip(), response.text
    assert isinstance(message, str) and message.strip(), response.text
    assert any("\u4e00" <= char <= "\u9fff" for char in message), message
    return detail
