"""AC: 补资料 4 例（查验后可重提、缺件拒绝、版本递增、超时未补转拒绝）。"""
from __future__ import annotations

from support import (
    clock_headers,
    get_declaration,
    must_create,
    send_callback,
)


async def _inspecting(client, submission_no: str):
    data = await must_create(client, submission_no, value_cents=180_000)
    declaration = data["declarations"][0]
    response = await send_callback(
        client,
        declaration["declaration_no"],
        version=2,
        status="inspecting",
        declared_value_cents=declaration["declared_value_cents"],
    )
    assert response.status_code == 200 and response.json()["applied"] is True
    return declaration


async def test_inspecting_declaration_can_supplement_and_resubmit(client):
    declaration = await _inspecting(client, "SUP-OK-001")
    response = await client.post(
        f"/api/v1/declarations/{declaration['declaration_no']}/supplements",
        json={"documents": ["invoice", "packing_list"], "note": "补齐商业发票与装箱单"},
        headers=clock_headers(),
    )
    assert response.status_code == 200, response.text
    assert response.json()["status"] == "submitted"


async def test_missing_required_documents_is_rejected(client):
    declaration = await _inspecting(client, "SUP-MISS-001")
    response = await client.post(
        f"/api/v1/declarations/{declaration['declaration_no']}/supplements",
        json={"documents": ["invoice"], "note": "缺少装箱单"},
        headers=clock_headers(),
    )
    assert response.status_code == 422, response.text
    assert response.json()["detail"]["code"] == "missing_documents"
    current = await get_declaration(client, declaration["declaration_no"])
    assert current["status"] == "inspecting"


async def test_supplement_increments_declaration_version(client):
    declaration = await _inspecting(client, "SUP-VER-001")
    before = await get_declaration(client, declaration["declaration_no"])
    assert before["version"] == 2
    response = await client.post(
        f"/api/v1/declarations/{declaration['declaration_no']}/supplements",
        json={"documents": ["invoice", "packing_list"]},
        headers=clock_headers(),
    )
    assert response.status_code == 200, response.text
    after = response.json()
    assert after["version"] == before["version"] + 1
    assert after["status"] == "submitted"


async def test_overdue_supplement_turns_rejected(client):
    data = await must_create(client, "SUP-DUE-001", value_cents=180_000)
    declaration = data["declarations"][0]
    inspecting = await send_callback(
        client,
        declaration["declaration_no"],
        version=2,
        status="inspecting",
        declared_value_cents=declaration["declared_value_cents"],
        supplement_due_at="2026-12-27T09:00:00Z",
    )
    assert inspecting.status_code == 200, inspecting.text
    sweep = await client.post(
        "/api/v1/maintenance/expire-supplements",
        json={},
        headers=clock_headers(),
    )
    assert sweep.status_code == 200, sweep.text
    assert declaration["declaration_no"] in sweep.json()["declaration_nos"]
    current = await get_declaration(client, declaration["declaration_no"])
    assert current["status"] == "rejected"
