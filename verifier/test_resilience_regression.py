"""AC: 限流熔断与回归 5 个后端例（429 退避、5 次失败熔断 60 秒、熔断期不打平台、丢回执轮询、409/422）。"""
from __future__ import annotations

import time

from support import (
    assert_business_error,
    clock_headers,
    create_declaration,
    get_declaration,
    must_create,
    simulator_mode,
    simulator_receipt,
    simulator_script,
    simulator_stats,
)


async def test_429_backs_off_then_succeeds(client):
    await simulator_script([{"mode": "429", "retry_after": 1}, {"mode": "ok"}])
    started = time.monotonic()
    response = await create_declaration(client, "RES-429-001", value_cents=120_000)
    elapsed = time.monotonic() - started
    assert response.status_code == 201, response.text
    assert response.json()["status"] == "submitted"
    stats = await simulator_stats()
    assert stats["calls"] == 2
    assert elapsed >= 0.8, f"429 之后没有退避，耗时 {elapsed:.3f}s"


async def test_five_consecutive_failures_open_breaker_for_sixty_seconds(client):
    await simulator_mode("500")
    for index in range(5):
        response = await create_declaration(
            client, f"RES-BREAK-{index}-001", value_cents=120_000, now_seconds=index
        )
        assert response.status_code == 502, response.text
    assert (await simulator_stats())["calls"] == 5
    await simulator_mode("ok")
    blocked = await create_declaration(
        client, "RES-BREAK-6-001", value_cents=120_000, now_seconds=20
    )
    assert blocked.status_code == 503, blocked.text
    assert blocked.json()["detail"]["code"] == "platform_circuit_open"
    recovered = await create_declaration(
        client, "RES-BREAK-7-001", value_cents=120_000, now_seconds=70
    )
    assert recovered.status_code == 201, recovered.text
    assert (await simulator_stats())["calls"] == 6


async def test_open_breaker_does_not_call_platform(client):
    await simulator_mode("500")
    for index in range(5):
        response = await create_declaration(
            client, f"RES-NOCALL-{index}-001", value_cents=120_000, now_seconds=index
        )
        assert response.status_code == 502, response.text
    assert (await simulator_stats())["calls"] == 5
    await simulator_mode("ok")
    blocked = await create_declaration(
        client, "RES-NOCALL-6-001", value_cents=120_000, now_seconds=20
    )
    assert blocked.status_code == 503, blocked.text
    assert (await simulator_stats())["calls"] == 5


async def test_lost_callback_is_repaired_by_polling(client):
    data = await must_create(client, "RES-POLL-001", value_cents=120_000)
    declaration = data["declarations"][0]
    await simulator_receipt(
        declaration["declaration_no"],
        status="released",
        version=2,
    )
    response = await client.post(
        f"/api/v1/declarations/{declaration['declaration_no']}/sync",
        json={},
        headers=clock_headers(),
    )
    assert response.status_code == 200, response.text
    current = response.json()
    assert current["status"] == "released"
    assert current["version"] == 2
    persisted = await get_declaration(client, declaration["declaration_no"])
    assert persisted["status"] == "released"


async def test_error_codes_are_409_and_422(client):
    data = await must_create(client, "RES-ERR-001", value_cents=120_000)
    declaration = data["declarations"][0]
    conflict = await client.post(
        f"/api/v1/declarations/{declaration['declaration_no']}/supplements",
        json={"documents": ["invoice", "packing_list"]},
        headers=clock_headers(),
    )
    assert conflict.status_code == 409, conflict.text
    assert conflict.json()["detail"]["code"] == "invalid_state"
    invalid = await create_declaration(
        client, "RES-ERR-002", value_cents=120_000, hs_code="HS-9999"
    )
    assert_business_error(invalid, 422)
    listed = await client.get("/api/v1/declarations", params={"limit": 200})
    assert listed.json()["total"] == 1
