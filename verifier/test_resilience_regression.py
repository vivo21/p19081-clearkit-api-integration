"""AC: 限流熔断与回归 5 个后端例（429 退避、5 次失败熔断 60 秒、熔断期不打平台、丢回执轮询留档与税差、409/422）。"""
from __future__ import annotations

import json
import time

import httpx
from sqlalchemy import text

from app.db import engine
from support import (
    BUSINESS_DATE,
    HS_RATE_3,
    PLATFORM_URL,
    REGION_SOUTH,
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


async def _platform_declaration_text(declaration_no: str) -> str:
    """直接读取平台模拟器的原始响应文本，作为轮询 raw_body 的独立 oracle。"""
    async with httpx.AsyncClient(base_url=PLATFORM_URL, timeout=10) as simulator:
        response = await simulator.get(f"/v1/declarations/{declaration_no}")
    assert response.status_code == 200, response.text
    return response.text


async def _poll_events(declaration_no: str) -> list[dict]:
    """按 TASK §4.7 直接查 callback_events 中该申报单的 source=poll 事件。"""
    async with engine.connect() as conn:
        result = await conn.execute(
            text(
                "SELECT event_id, version, status, source, applied, outcome, raw_body "
                "FROM callback_events WHERE declaration_no = :declaration_no AND source = 'poll' "
                "ORDER BY id"
            ),
            {"declaration_no": declaration_no},
        )
        return [dict(row._mapping) for row in result]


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
    data = await must_create(
        client,
        "RES-POLL-001",
        value_cents=120_000,
        hs_code=HS_RATE_3,
        region=REGION_SOUTH,
    )
    declaration = data["declarations"][0]
    declaration_no = declaration["declaration_no"]
    await simulator_receipt(
        declaration_no,
        status="released",
        version=2,
        tax_cents=4321,
    )
    platform_body = await _platform_declaration_text(declaration_no)
    assert platform_body != json.dumps(
        json.loads(platform_body), ensure_ascii=False, sort_keys=True, separators=(",", ":")
    ), "模拟器响应不是排序后的紧凑 JSON，测试需要未改写原文"
    response = await client.post(
        f"/api/v1/declarations/{declaration_no}/sync",
        json={},
        headers=clock_headers(),
    )
    assert response.status_code == 200, response.text
    current = response.json()
    assert current["status"] == "released"
    assert current["version"] == 2
    assert current["platform_tax_cents"] == 4321
    assert current["tax_difference_cents"] == 721
    persisted = await get_declaration(client, declaration_no)
    assert persisted["status"] == "released"
    assert persisted["version"] == 2

    events = await _poll_events(declaration_no)
    assert len(events) == 1
    event = events[0]
    assert event["version"] == 2
    assert event["status"] == "released"
    assert event["applied"] is True
    assert event["outcome"] == "applied"
    assert event["raw_body"] == platform_body
    archived = json.loads(event["raw_body"])
    assert archived["declaration_no"] == declaration_no
    assert archived["version"] == 2
    assert archived["status"] == "released"
    assert archived["declared_value_cents"] == 120_000
    assert archived["tax_cents"] == 4321

    differences = await client.get(
        "/api/v1/tax-differences", params={"declaration_no": declaration_no}
    )
    assert differences.status_code == 200, differences.text
    rows = differences.json()
    assert len(rows) == 1
    assert rows[0]["event_id"] == event["event_id"]
    assert rows[0]["expected_tax_cents"] == 3600
    assert rows[0]["callback_tax_cents"] == 4321
    assert rows[0]["difference_cents"] == 721
    assert rows[0]["business_date"] == BUSINESS_DATE

    # 终态后更高版本的轮询：归档 source=poll 事件但 application 被拒绝。
    await simulator_receipt(declaration_no, status="rejected", version=3, tax_cents=9999)
    terminal_platform_body = await _platform_declaration_text(declaration_no)
    terminal_response = await client.post(
        f"/api/v1/declarations/{declaration_no}/sync",
        json={},
        headers=clock_headers(),
    )
    assert terminal_response.status_code == 200, terminal_response.text
    assert terminal_response.json()["status"] == "released"
    assert terminal_response.json()["version"] == 2
    events = await _poll_events(declaration_no)
    assert len(events) == 2
    ignored = events[1]
    assert ignored["version"] == 3
    assert ignored["status"] == "rejected"
    assert ignored["applied"] is False
    assert ignored["outcome"] == "terminal_state"
    assert ignored["raw_body"] == terminal_platform_body
    ignored_body = json.loads(ignored["raw_body"])
    assert ignored_body["version"] == 3
    assert ignored_body["status"] == "rejected"

    # 旧版本轮询也不会回退，且仍会被留档。
    await simulator_receipt(declaration_no, status="submitted", version=1, tax_cents=0)
    stale_platform_body = await _platform_declaration_text(declaration_no)
    stale_response = await client.post(
        f"/api/v1/declarations/{declaration_no}/sync",
        json={},
        headers=clock_headers(),
    )
    assert stale_response.status_code == 200, stale_response.text
    assert stale_response.json()["status"] == "released"
    assert stale_response.json()["version"] == 2
    events = await _poll_events(declaration_no)
    assert len(events) == 3
    stale = events[2]
    assert stale["version"] == 1
    assert stale["status"] == "submitted"
    assert stale["applied"] is False
    assert stale["outcome"] == "stale_version"
    assert stale["raw_body"] == stale_platform_body
    assert json.loads(stale["raw_body"])["version"] == 1
    rows = (
        await client.get(
            "/api/v1/tax-differences", params={"declaration_no": declaration_no}
        )
    ).json()
    assert len(rows) == 1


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
