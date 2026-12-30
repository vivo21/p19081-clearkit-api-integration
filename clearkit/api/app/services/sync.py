"""丢回执时的主动轮询补齐。"""
from __future__ import annotations

import datetime as dt
import json

import httpx
from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.models import CallbackEvent, Declaration, HsCode
from app.schemas import DeclarationOut
from app.services import core, state_machine, tax


async def sync_declaration(
    session: AsyncSession, declaration_no: str, now: dt.datetime
) -> DeclarationOut:
    declaration = (
        await session.execute(
            select(Declaration).where(Declaration.declaration_no == declaration_no)
        )
    ).scalar_one_or_none()
    if declaration is None:
        raise HTTPException(status_code=404, detail={"code": "not_found", "message": "申报单不存在"})
    try:
        async with httpx.AsyncClient(
            base_url=settings.platform_url, timeout=settings.platform_timeout_seconds
        ) as client:
            response = await client.get(f"/v1/declarations/{declaration_no}")
    except httpx.HTTPError as exc:
        raise HTTPException(
            status_code=502,
            detail={"code": "platform_unavailable", "message": f"清关平台暂不可用：{exc}"},
        ) from exc
    if response.status_code == 404:
        raise HTTPException(status_code=404, detail={"code": "not_found", "message": "平台没有该申报单"})
    if response.status_code >= 400:
        raise HTTPException(
            status_code=502,
            detail={"code": "platform_unavailable", "message": f"平台返回 {response.status_code}"},
        )
    raw_body = response.text
    data = json.loads(raw_body)
    version = int(data.get("version", 1))
    target_status = str(data.get("status", "submitted"))
    if target_status not in {"draft", "submitted", "inspecting", "released", "rejected", "returned"}:
        raise HTTPException(status_code=502, detail={"code": "platform_bad_receipt", "message": "平台回执状态非法"})
    declared_value = int(data.get("declared_value_cents", declaration.declared_value_cents))
    tax_cents = int(data.get("tax_cents", declaration.expected_tax_cents))
    business_date = (
        dt.date.fromisoformat(data["business_date"])
        if data.get("business_date")
        else declaration.business_date
    )
    outcome = state_machine.decide(declaration.status, declaration.version, target_status, version)
    applied = outcome == "applied"
    event_id = f"POLL-{declaration_no}-V{version}"
    existing = (
        await session.execute(select(CallbackEvent).where(CallbackEvent.event_id == event_id))
    ).scalar_one_or_none()
    if existing is None:
        if applied:
            hs = await session.get(HsCode, declaration.hs_code)
            if hs is None:
                raise HTTPException(status_code=422, detail={"code": "unknown_hs_code", "message": "商品编码不存在"})
            declaration.status = target_status
            declaration.version = version
            declaration.updated_at = now
            expected = core.calc_tax(declaration.declared_value_cents, hs.tax_rate_bp)
            declaration.expected_tax_cents = expected
            declaration.platform_tax_cents = tax_cents
            declaration.tax_difference_cents = await tax.record_difference(
                session,
                declaration_no=declaration.declaration_no,
                event_id=event_id,
                expected_tax_cents=expected,
                callback_tax_cents=tax_cents,
                business_date=business_date,
                now=now,
            )
            if target_status == "inspecting" and data.get("supplement_due_at"):
                declaration.supplement_due_at = core.as_utc(dt.datetime.fromisoformat(data["supplement_due_at"]))
        session.add(
            CallbackEvent(
                event_id=event_id,
                declaration_no=declaration.declaration_no,
                nonce=f"POLL-NONCE-{declaration_no}-{version}",
                version=version,
                status=target_status,
                declared_value_cents=declared_value,
                tax_cents=tax_cents,
                callback_timestamp=now,
                received_at=now,
                business_date=business_date,
                source="poll",
                raw_body=raw_body,
                signature="",
                applied=applied,
                outcome=outcome,
                supplement_due_at=core.as_utc(dt.datetime.fromisoformat(data["supplement_due_at"]))
                if data.get("supplement_due_at")
                else None,
            )
        )
        await session.commit()
    await session.refresh(declaration)
    return DeclarationOut.model_validate(declaration)
