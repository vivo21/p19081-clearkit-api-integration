"""AC: 回执验签与幂等 6 例（合法接受、篡改 401、超窗 401、nonce 重放 401、重复回执幂等、原文留档）。"""
from __future__ import annotations

import json

from support import (
    NOW_TEXT,
    callback_payload,
    encode_payload,
    get_declaration,
    must_create,
    send_callback,
    sign_bytes,
)


async def test_valid_signature_callback_is_accepted(client):
    data = await must_create(client, "CB-VALID-001", value_cents=250_000)
    declaration = data["declarations"][0]
    response = await send_callback(
        client,
        declaration["declaration_no"],
        version=2,
        status="inspecting",
        declared_value_cents=declaration["declared_value_cents"],
    )
    assert response.status_code == 200, response.text
    ack = response.json()
    assert ack["accepted"] is True and ack["applied"] is True
    current = await get_declaration(client, declaration["declaration_no"])
    assert current["status"] == "inspecting"
    assert current["version"] == 2


async def test_tampered_callback_is_rejected_401(client):
    data = await must_create(client, "CB-TAMPER-001", value_cents=250_000)
    declaration = data["declarations"][0]
    response = await send_callback(
        client,
        declaration["declaration_no"],
        version=2,
        status="released",
        declared_value_cents=declaration["declared_value_cents"],
        tamper=True,
    )
    assert response.status_code == 401, response.text
    current = await get_declaration(client, declaration["declaration_no"])
    assert current["status"] == "submitted"
    assert current["version"] == 1


async def test_callback_timestamp_outside_window_is_rejected_401(client):
    data = await must_create(client, "CB-WINDOW-001", value_cents=250_000)
    declaration = data["declarations"][0]
    response = await send_callback(
        client,
        declaration["declaration_no"],
        version=2,
        status="inspecting",
        declared_value_cents=declaration["declared_value_cents"],
        timestamp="2026-12-27T09:50:00Z",
    )
    assert response.status_code == 401, response.text
    current = await get_declaration(client, declaration["declaration_no"])
    assert current["status"] == "submitted"


async def test_callback_nonce_replay_is_rejected_401(client):
    data = await must_create(client, "CB-NONCE-001", value_cents=250_000)
    declaration = data["declarations"][0]
    first = await send_callback(
        client,
        declaration["declaration_no"],
        version=2,
        status="inspecting",
        declared_value_cents=declaration["declared_value_cents"],
        event_id="EVT-NONCE-FIRST",
        nonce="NONCE-REPLAY-FIXED",
    )
    assert first.status_code == 200, first.text
    second = await send_callback(
        client,
        declaration["declaration_no"],
        version=3,
        status="released",
        declared_value_cents=declaration["declared_value_cents"],
        event_id="EVT-NONCE-SECOND",
        nonce="NONCE-REPLAY-FIXED",
    )
    assert second.status_code == 401, second.text
    current = await get_declaration(client, declaration["declaration_no"])
    assert current["status"] == "inspecting"
    assert current["version"] == 2


async def test_duplicate_callback_event_is_idempotent(client):
    data = await must_create(client, "CB-DUP-001", value_cents=250_000)
    declaration = data["declarations"][0]
    kwargs = dict(
        version=2,
        status="released",
        declared_value_cents=declaration["declared_value_cents"],
        event_id="EVT-DUP-FIXED",
        nonce="NONCE-DUP-FIXED",
    )
    first = await send_callback(client, declaration["declaration_no"], **kwargs)
    assert first.status_code == 200, first.text
    second = await send_callback(client, declaration["declaration_no"], **kwargs)
    assert second.status_code == 200, second.text
    assert first.json()["duplicate"] is False
    assert second.json()["duplicate"] is True
    current = await get_declaration(client, declaration["declaration_no"])
    assert current["status"] == "released"
    assert current["version"] == 2


async def test_raw_callback_body_is_archived_verbatim(client):
    data = await must_create(client, "CB-RAW-001", value_cents=250_000)
    declaration = data["declarations"][0]
    payload = callback_payload(
        declaration["declaration_no"],
        version=2,
        status="inspecting",
        declared_value_cents=declaration["declared_value_cents"],
        event_id="EVT-RAW-FIXED",
        nonce="NONCE-RAW-FIXED",
        timestamp=NOW_TEXT,
    )
    raw = json.dumps(payload, ensure_ascii=False, indent=2).encode("utf-8")
    response = await client.post(
        "/api/v1/callbacks/customs",
        content=raw,
        headers={
            "Content-Type": "application/json",
            "X-ClearKit-Signature": sign_bytes(raw),
            "X-ClearKit-Now": NOW_TEXT,
        },
    )
    assert response.status_code == 200, response.text
    archived = await client.get("/api/v1/callbacks/events/EVT-RAW-FIXED")
    assert archived.status_code == 200, archived.text
    assert archived.json()["raw_body"] == raw.decode("utf-8")
