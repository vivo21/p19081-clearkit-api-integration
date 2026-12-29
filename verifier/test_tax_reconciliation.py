"""AC: 税费与对账 4 例（试算、回执税费差异、日终一致、三类差异报告）。"""
from __future__ import annotations

from support import (
    BUSINESS_DATE,
    HS_RATE_3,
    HS_ZERO,
    get_declaration,
    must_create,
    send_callback,
)


async def test_tax_quote_matches_rate_table(client):
    response = await client.post(
        "/api/v1/tax/quote",
        json={"hs_code": HS_RATE_3, "declared_value_cents": 123_456},
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["tax_rate_bp"] == 300
    # 独立字面 oracle：123456 × 3% = 3703.68 分，四舍五入到分 = 3704。
    assert body["tax_cents"] == 3704


async def test_callback_tax_difference_is_recorded(client):
    data = await must_create(
        client, "TAX-DIFF-001", value_cents=123_456, hs_code=HS_RATE_3, region="NORTH"
    )
    declaration = data["declarations"][0]
    response = await send_callback(
        client,
        declaration["declaration_no"],
        version=2,
        status="inspecting",
        declared_value_cents=declaration["declared_value_cents"],
        tax_cents=9_999,
    )
    assert response.status_code == 200 and response.json()["applied"] is True
    current = await get_declaration(client, declaration["declaration_no"])
    assert current["platform_tax_cents"] == 9_999
    assert current["tax_difference_cents"] == 6_295
    differences = await client.get(
        "/api/v1/tax-differences", params={"declaration_no": declaration["declaration_no"]}
    )
    assert differences.status_code == 200, differences.text
    rows = differences.json()
    assert len(rows) == 1
    assert rows[0]["expected_tax_cents"] == 3_704
    assert rows[0]["callback_tax_cents"] == 9_999
    assert rows[0]["difference_cents"] == 6_295


async def test_day_end_reconciliation_consistent_when_clean(client):
    data = await must_create(client, "REC-CLEAN-001", value_cents=500_000, hs_code=HS_ZERO)
    declaration = data["declarations"][0]
    response = await send_callback(
        client,
        declaration["declaration_no"],
        version=2,
        status="released",
        declared_value_cents=declaration["declared_value_cents"],
    )
    assert response.status_code == 200 and response.json()["applied"] is True
    report = await client.get(f"/api/v1/reconciliation/{BUSINESS_DATE}")
    assert report.status_code == 200, report.text
    body = report.json()
    assert body["counts"] == {
        "missing_receipt": 0,
        "amount_difference": 0,
        "status_difference": 0,
    }
    assert body["items"] == {
        "missing_receipt": [],
        "amount_difference": [],
        "status_difference": [],
    }


async def test_reconciliation_reports_three_difference_classes(client):
    missing = await must_create(client, "REC-MISSING-001", value_cents=100_000, hs_code=HS_ZERO)
    amount = await must_create(client, "REC-AMOUNT-001", value_cents=200_000, hs_code=HS_ZERO)
    status = await must_create(client, "REC-STATUS-001", value_cents=300_000, hs_code=HS_ZERO)

    a = missing["declarations"][0]
    b = amount["declarations"][0]
    c = status["declarations"][0]

    b_response = await send_callback(
        client,
        b["declaration_no"],
        version=2,
        status="released",
        declared_value_cents=199_500,
    )
    assert b_response.status_code == 200 and b_response.json()["applied"] is True

    c_rejected = await send_callback(
        client,
        c["declaration_no"],
        version=2,
        status="rejected",
        declared_value_cents=300_000,
    )
    assert c_rejected.status_code == 200 and c_rejected.json()["applied"] is True
    c_later = await send_callback(
        client,
        c["declaration_no"],
        version=4,
        status="released",
        declared_value_cents=300_000,
    )
    assert c_later.status_code == 200 and c_later.json()["applied"] is False

    report = await client.get(f"/api/v1/reconciliation/{BUSINESS_DATE}")
    assert report.status_code == 200, report.text
    body = report.json()
    assert body["counts"] == {
        "missing_receipt": 1,
        "amount_difference": 1,
        "status_difference": 1,
    }
    for key in ("missing_receipt", "amount_difference", "status_difference"):
        assert len(body["items"][key]) == body["counts"][key]
    assert [item["declaration_no"] for item in body["items"]["missing_receipt"]] == [
        a["declaration_no"]
    ]
    assert [item["declaration_no"] for item in body["items"]["amount_difference"]] == [
        b["declaration_no"]
    ]
    assert [item["declaration_no"] for item in body["items"]["status_difference"]] == [
        c["declaration_no"]
    ]
