"""税费差异记录。"""
from __future__ import annotations

import datetime as dt

from sqlalchemy.ext.asyncio import AsyncSession

from app.models import TaxDifference


async def record_difference(
    session: AsyncSession,
    *,
    declaration_no: str,
    event_id: str,
    expected_tax_cents: int,
    callback_tax_cents: int,
    business_date: dt.date,
    now: dt.datetime,
) -> int:
    difference = callback_tax_cents - expected_tax_cents
    if difference != 0:
        session.add(
            TaxDifference(
                declaration_no=declaration_no,
                event_id=event_id,
                expected_tax_cents=expected_tax_cents,
                callback_tax_cents=callback_tax_cents,
                difference_cents=difference,
                business_date=business_date,
                created_at=now,
            )
        )
    return difference
