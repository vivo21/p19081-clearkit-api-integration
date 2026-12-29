"""AC: 状态机与版本 6 例（草稿提交、查验放行、拒绝终端、退运终端、旧版不回退、乱序取最新）。"""
from __future__ import annotations

from support import clock_headers, get_declaration, must_create, send_callback


async def test_draft_can_be_submitted_to_declared(client):
    data = await must_create(client, "ST-DRAFT-001", value_cents=150_000, submit=False)
    declaration = data["declarations"][0]
    assert declaration["status"] == "draft"
    response = await client.post(
        f"/api/v1/declarations/{declaration['declaration_no']}/submit",
        json={},
        headers=clock_headers(),
    )
    assert response.status_code == 200, response.text
    submitted = response.json()
    assert submitted["status"] == "submitted"
    assert submitted["receipt_no"] and submitted["receipt_no"].startswith("CLR-REC-")


async def test_inspecting_to_released(client):
    data = await must_create(client, "ST-RELEASE-001", value_cents=150_000)
    declaration = data["declarations"][0]
    first = await send_callback(
        client,
        declaration["declaration_no"],
        version=2,
        status="inspecting",
        declared_value_cents=declaration["declared_value_cents"],
    )
    assert first.status_code == 200 and first.json()["applied"] is True
    second = await send_callback(
        client,
        declaration["declaration_no"],
        version=3,
        status="released",
        declared_value_cents=declaration["declared_value_cents"],
    )
    assert second.status_code == 200 and second.json()["applied"] is True
    current = await get_declaration(client, declaration["declaration_no"])
    assert current["status"] == "released"
    assert current["version"] == 3


async def test_rejected_is_terminal(client):
    data = await must_create(client, "ST-REJECT-001", value_cents=150_000)
    declaration = data["declarations"][0]
    rejected = await send_callback(
        client,
        declaration["declaration_no"],
        version=2,
        status="rejected",
        declared_value_cents=declaration["declared_value_cents"],
    )
    assert rejected.status_code == 200 and rejected.json()["applied"] is True
    higher = await send_callback(
        client,
        declaration["declaration_no"],
        version=3,
        status="released",
        declared_value_cents=declaration["declared_value_cents"],
        event_id="EVT-REJ-HIGH",
        nonce="NONCE-REJ-HIGH",
    )
    assert higher.status_code == 200
    assert higher.json()["applied"] is False
    assert higher.json()["reason"] == "terminal_state"
    stale = await send_callback(
        client,
        declaration["declaration_no"],
        version=1,
        status="inspecting",
        declared_value_cents=declaration["declared_value_cents"],
        event_id="EVT-REJ-LOW",
        nonce="NONCE-REJ-LOW",
    )
    assert stale.status_code == 200
    assert stale.json()["applied"] is False
    assert stale.json()["reason"] == "stale_version"
    same = await send_callback(
        client,
        declaration["declaration_no"],
        version=2,
        status="released",
        declared_value_cents=declaration["declared_value_cents"],
        event_id="EVT-REJ-SAME",
        nonce="NONCE-REJ-SAME",
    )
    assert same.status_code == 200
    assert same.json()["applied"] is False
    assert same.json()["reason"] == "duplicate_version"
    current = await get_declaration(client, declaration["declaration_no"])
    assert current["status"] == "rejected"
    assert current["version"] == 2


async def test_returned_is_terminal(client):
    data = await must_create(client, "ST-RETURN-001", value_cents=150_000)
    declaration = data["declarations"][0]
    returned = await send_callback(
        client,
        declaration["declaration_no"],
        version=2,
        status="returned",
        declared_value_cents=declaration["declared_value_cents"],
    )
    assert returned.status_code == 200 and returned.json()["applied"] is True
    higher = await send_callback(
        client,
        declaration["declaration_no"],
        version=3,
        status="released",
        declared_value_cents=declaration["declared_value_cents"],
        event_id="EVT-RET-HIGH",
        nonce="NONCE-RET-HIGH",
    )
    assert higher.status_code == 200
    assert higher.json()["applied"] is False
    assert higher.json()["reason"] == "terminal_state"
    stale = await send_callback(
        client,
        declaration["declaration_no"],
        version=1,
        status="inspecting",
        declared_value_cents=declaration["declared_value_cents"],
        event_id="EVT-RET-LOW",
        nonce="NONCE-RET-LOW",
    )
    assert stale.status_code == 200
    assert stale.json()["applied"] is False
    assert stale.json()["reason"] == "stale_version"
    same = await send_callback(
        client,
        declaration["declaration_no"],
        version=2,
        status="released",
        declared_value_cents=declaration["declared_value_cents"],
        event_id="EVT-RET-SAME",
        nonce="NONCE-RET-SAME",
    )
    assert same.status_code == 200
    assert same.json()["applied"] is False
    assert same.json()["reason"] == "duplicate_version"
    current = await get_declaration(client, declaration["declaration_no"])
    assert current["status"] == "returned"
    assert current["version"] == 2


async def test_old_version_callback_does_not_rollback_state(client):
    data = await must_create(client, "ST-OLD-001", value_cents=150_000)
    declaration = data["declarations"][0]
    await send_callback(
        client,
        declaration["declaration_no"],
        version=2,
        status="inspecting",
        declared_value_cents=declaration["declared_value_cents"],
    )
    released = await send_callback(
        client,
        declaration["declaration_no"],
        version=3,
        status="released",
        declared_value_cents=declaration["declared_value_cents"],
    )
    assert released.status_code == 200 and released.json()["applied"] is True
    stale = await send_callback(
        client,
        declaration["declaration_no"],
        version=1,
        status="inspecting",
        declared_value_cents=declaration["declared_value_cents"],
        event_id="EVT-REL-LOW",
        nonce="NONCE-REL-LOW",
    )
    assert stale.status_code == 200
    assert stale.json()["applied"] is False
    assert stale.json()["reason"] == "stale_version"
    same = await send_callback(
        client,
        declaration["declaration_no"],
        version=3,
        status="released",
        declared_value_cents=declaration["declared_value_cents"],
        event_id="EVT-REL-SAME",
        nonce="NONCE-REL-SAME",
    )
    assert same.status_code == 200
    assert same.json()["applied"] is False
    assert same.json()["reason"] == "duplicate_version"
    higher = await send_callback(
        client,
        declaration["declaration_no"],
        version=4,
        status="inspecting",
        declared_value_cents=declaration["declared_value_cents"],
        event_id="EVT-REL-HIGH",
        nonce="NONCE-REL-HIGH",
    )
    assert higher.status_code == 200
    assert higher.json()["applied"] is False
    assert higher.json()["reason"] == "terminal_state"
    current = await get_declaration(client, declaration["declaration_no"])
    assert current["status"] == "released"
    assert current["version"] == 3


async def test_out_of_order_callbacks_take_latest_version(client):
    data = await must_create(client, "ST-ORDER-001", value_cents=150_000)
    declaration = data["declarations"][0]
    latest = await send_callback(
        client,
        declaration["declaration_no"],
        version=4,
        status="inspecting",
        declared_value_cents=declaration["declared_value_cents"],
    )
    assert latest.status_code == 200 and latest.json()["applied"] is True
    older = await send_callback(
        client,
        declaration["declaration_no"],
        version=3,
        status="released",
        declared_value_cents=declaration["declared_value_cents"],
    )
    assert older.status_code == 200
    assert older.json()["applied"] is False
    assert older.json()["reason"] == "stale_version"
    current = await get_declaration(client, declaration["declaration_no"])
    assert current["status"] == "inspecting"
    assert current["version"] == 4
