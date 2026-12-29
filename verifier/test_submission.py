"""AC: 申报提交 6 例（正常受理、同申报号幂等、每份不超限额、合计守恒、缺编码拒绝、目的关区受限拒绝）。"""
from __future__ import annotations

from support import (
    HS_ZERO,
    REGION_SOUTH,
    clock_headers,
    create_declaration,
    must_create,
    simulator_stats,
)


async def test_normal_declaration_returns_receipt(client):
    data = await must_create(client, "SUB-NORMAL-001", value_cents=123_456, hs_code=HS_ZERO)
    assert data["piece_count"] == 1
    assert data["receipt_no"] and data["receipt_no"].startswith("CLR-REC-")
    declaration = data["declarations"][0]
    assert declaration["status"] == "submitted"
    assert declaration["receipt_no"] and declaration["receipt_no"].startswith(data["receipt_no"])


async def test_same_submission_no_is_idempotent(client):
    first = await create_declaration(client, "SUB-IDEM-001", value_cents=300_000)
    assert first.status_code == 201, first.text
    second = await create_declaration(client, "SUB-IDEM-001", value_cents=300_000)
    assert second.status_code == 200, second.text
    body = second.json()
    assert body["idempotent_replay"] is True
    assert body["declarations"][0]["declaration_no"] == first.json()["declarations"][0]["declaration_no"]
    assert body["receipt_no"] == first.json()["receipt_no"]
    listed = await client.get("/api/v1/declarations", params={"limit": 200})
    assert listed.json()["total"] == 1
    stats = await simulator_stats()
    assert stats["calls"] == 1


async def test_over_value_order_splits_within_region_limit(client):
    total = 16_123_456
    data = await must_create(
        client,
        "SUB-SPLIT-001",
        value_cents=total,
        region=REGION_SOUTH,
    )
    assert data["piece_count"] >= 2
    assert len(data["declarations"]) == data["piece_count"]
    assert all(piece["declared_value_cents"] <= 7_000_000 for piece in data["declarations"])
    assert all(piece["status"] == "submitted" for piece in data["declarations"])


async def test_split_amounts_sum_to_original(client):
    total = 16_123_456
    data = await must_create(
        client,
        "SUB-SPLIT-002",
        value_cents=total,
        region=REGION_SOUTH,
    )
    assert sum(piece["declared_value_cents"] for piece in data["declarations"]) == total


async def test_missing_hs_code_is_rejected(client):
    payload = {
        "submission_no": "SUB-NO-HS-001",
        "order_no": "ORD-NO-HS-001",
        "destination_region_code": "EAST",
        "declared_value_cents": 100_000,
        "business_date": "2026-12-27",
        "submit": True,
    }
    response = await client.post(
        "/api/v1/declarations", json=payload, headers=clock_headers()
    )
    assert response.status_code == 422
    listed = await client.get("/api/v1/declarations", params={"limit": 200})
    assert listed.json()["total"] == 0


async def test_restricted_destination_is_rejected(client):
    response = await create_declaration(
        client,
        "SUB-RESTRICTED-001",
        region="NORTH",
        hs_code=HS_ZERO,
        value_cents=100_000,
    )
    assert response.status_code == 422, response.text
    assert response.json()["detail"]["code"] == "destination_restricted"
    listed = await client.get("/api/v1/declarations", params={"limit": 200})
    assert listed.json()["total"] == 0
