import asyncio
import datetime as dt
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LOCAL_DSN = ROOT / ".local" / "pg_dsn.txt"
os.environ["CLEARKIT_DATABASE_URL"] = (
    os.environ.get("CLEARKIT_DATABASE_URL") or LOCAL_DSN.read_text(encoding="utf-8").strip()
)
os.environ.setdefault("CLEARKIT_PLATFORM_URL", "http://127.0.0.1:8228")
os.environ.setdefault("CLEARKIT_CALLBACK_SECRET", "clearkit-sandbox-secret")
sys.path.insert(0, str(ROOT / "clearkit" / "api"))
sys.path.insert(0, str(ROOT / "verifier"))

import httpx
from httpx import ASGITransport, AsyncClient

from app.db import SessionLocal, engine
from app.main import app
from app.models import Base, PlatformCircuit
from app.seed import meta_rows
from support import HS_RATE_3, HS_ZERO, PLATFORM_URL, create_declaration, must_create, send_callback, simulator_reset


async def main():
    await simulator_reset()
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    regions, hs_rows = meta_rows()
    async with SessionLocal() as session:
        session.add_all(regions)
        session.add_all(hs_rows)
        session.add(
            PlatformCircuit(
                id=1,
                consecutive_failures=0,
                opened_at=None,
                updated_at=dt.datetime(2026, 12, 27, 10, 0, tzinfo=dt.timezone.utc),
            )
        )
        await session.commit()

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        async def send_and_record(
            declaration_no: str,
            value_cents: int,
            version: int,
            status: str,
            event_id: str,
            nonce: str,
            tax_cents: int = 0,
        ) -> dict:
            response = await send_callback(
                client,
                declaration_no,
                version=version,
                status=status,
                declared_value_cents=value_cents,
                tax_cents=tax_cents,
                event_id=event_id,
                nonce=nonce,
            )
            assert response.status_code == 200, response.text
            body = response.json()
            return {
                "version": body["version"],
                "status": body["status"],
                "reason": body["reason"],
                "applied": body["applied"],
            }

        q = await client.post(
            "/api/v1/tax/quote",
            json={"hs_code": HS_RATE_3, "declared_value_cents": 123_456},
        )
        d1 = await must_create(client, "EQ-001", value_cents=123_456, region="NORTH", hs_code=HS_RATE_3)
        a1 = d1["declarations"][0]
        await send_and_record(a1["declaration_no"], 123_456, 2, "inspecting", "EQ-EVT-1", "EQ-NONCE-1", 9_999)
        await send_and_record(a1["declaration_no"], 123_456, 3, "released", "EQ-EVT-2", "EQ-NONCE-2", 3_704)
        released_terminal = [
            await send_and_record(a1["declaration_no"], 123_456, 1, "inspecting", "EQ-REL-LOW", "EQ-REL-NONCE-LOW"),
            await send_and_record(a1["declaration_no"], 123_456, 3, "released", "EQ-REL-SAME", "EQ-REL-NONCE-SAME"),
            await send_and_record(a1["declaration_no"], 123_456, 4, "inspecting", "EQ-REL-HIGH", "EQ-REL-NONCE-HIGH"),
        ]

        d2 = await must_create(client, "EQ-002", value_cents=500_000, region="EAST", hs_code=HS_ZERO)
        a2 = d2["declarations"][0]
        await send_and_record(a2["declaration_no"], 500_000, 2, "rejected", "EQ-EVT-3", "EQ-NONCE-3")
        rejected_terminal = [
            await send_and_record(a2["declaration_no"], 500_000, 1, "inspecting", "EQ-REJ-LOW", "EQ-REJ-NONCE-LOW"),
            await send_and_record(a2["declaration_no"], 500_000, 2, "released", "EQ-REJ-SAME", "EQ-REJ-NONCE-SAME"),
            await send_and_record(a2["declaration_no"], 500_000, 4, "released", "EQ-REJ-HIGH", "EQ-REJ-NONCE-HIGH"),
        ]

        d3 = await must_create(client, "EQ-003", value_cents=500_000, region="EAST", hs_code=HS_ZERO)
        a3 = d3["declarations"][0]
        await send_and_record(a3["declaration_no"], 500_000, 2, "inspecting", "EQ-EVT-5", "EQ-NONCE-5")
        await send_and_record(a3["declaration_no"], 500_000, 3, "released", "EQ-EVT-6", "EQ-NONCE-6")
        await send_and_record(a3["declaration_no"], 500_000, 2, "inspecting", "EQ-EVT-7", "EQ-NONCE-7")

        d4 = await must_create(client, "EQ-004", value_cents=500_000, region="EAST", hs_code=HS_ZERO)
        a4 = d4["declarations"][0]
        await send_and_record(a4["declaration_no"], 500_000, 2, "returned", "EQ-EVT-8", "EQ-NONCE-8")
        returned_terminal = [
            await send_and_record(a4["declaration_no"], 500_000, 1, "inspecting", "EQ-RET-LOW", "EQ-RET-NONCE-LOW"),
            await send_and_record(a4["declaration_no"], 500_000, 2, "released", "EQ-RET-SAME", "EQ-RET-NONCE-SAME"),
            await send_and_record(a4["declaration_no"], 500_000, 3, "released", "EQ-RET-HIGH", "EQ-RET-NONCE-HIGH"),
        ]

        declarations = []
        for submission_no in ("EQ-001", "EQ-002", "EQ-003", "EQ-004"):
            listed = await client.get("/api/v1/declarations", params={"limit": 200})
            item = next(x for x in listed.json()["items"] if x["submission_no"] == submission_no)
            detail = await client.get(f"/api/v1/declarations/{item['declaration_no']}")
            x = detail.json()
            declarations.append({k: x[k] for k in ("declaration_no", "submission_no", "status", "version", "declared_value_cents", "expected_tax_cents", "platform_tax_cents", "tax_difference_cents")})
        diffs = await client.get("/api/v1/tax-differences")
        rows = sorted(
            [
                {k: x[k] for k in ("declaration_no", "event_id", "expected_tax_cents", "callback_tax_cents", "difference_cents", "business_date")}
                for x in diffs.json()
            ],
            key=lambda x: x["declaration_no"],
        )
        out = {
            "tax_quote": {k: q.json()[k] for k in ("tax_rate_bp", "tax_cents")},
            "declarations": declarations,
            "tax_differences": rows,
            "terminal_acks": {
                "released": released_terminal,
                "rejected": rejected_terminal,
                "returned": returned_terminal,
            },
        }
        serialized = json.dumps(out, ensure_ascii=False, sort_keys=True, indent=2) + "\n"
        if len(sys.argv) > 1:
            Path(sys.argv[1]).write_text(serialized, encoding="utf-8", newline="\n")
            print("wrote", sys.argv[1])
        else:
            print(serialized)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


if __name__ == "__main__":
    asyncio.run(main())
