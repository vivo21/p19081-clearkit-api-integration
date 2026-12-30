"""第二实现：表驱动状态机 + 版本号条件更新。"""
from __future__ import annotations

import datetime as dt

from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Declaration

TERMINAL_STATES = frozenset({"released", "rejected", "returned"})
TRANSITIONS = frozenset(
    {
        ("draft", "submitted"),
        ("submitted", "inspecting"),
        ("submitted", "released"),
        ("submitted", "rejected"),
        ("submitted", "returned"),
        ("inspecting", "inspecting"),
        ("inspecting", "released"),
        ("inspecting", "rejected"),
        ("inspecting", "returned"),
    }
)


def decide(current_status: str, current_version: int, new_status: str, new_version: int) -> str:
    if new_version < current_version:
        return "stale_version"
    if new_version == current_version:
        return "duplicate_version"
    if current_status in TERMINAL_STATES:
        return "terminal_state"
    if (current_status, new_status) not in TRANSITIONS:
        return "invalid_transition"
    return "applied"


async def apply_transition(
    session: AsyncSession,
    declaration: Declaration,
    *,
    new_status: str,
    new_version: int,
    expected_tax_cents: int,
    platform_tax_cents: int,
    tax_difference_cents: int,
    supplement_due_at: dt.datetime | None,
    now: dt.datetime,
) -> bool:
    """只在版本号仍小于回执版本且当前非终态时落库；并发下由 WHERE 条件裁决。"""
    statement = (
        update(Declaration)
        .where(
            Declaration.id == declaration.id,
            Declaration.version < new_version,
            Declaration.status.not_in(TERMINAL_STATES),
        )
        .values(
            status=new_status,
            version=new_version,
            expected_tax_cents=expected_tax_cents,
            platform_tax_cents=platform_tax_cents,
            tax_difference_cents=tax_difference_cents,
            supplement_due_at=supplement_due_at,
            updated_at=now,
        )
        .returning(Declaration.id)
    )
    result = await session.execute(statement)
    if result.scalar_one_or_none() is None:
        return False
    await session.refresh(declaration)
    return True
