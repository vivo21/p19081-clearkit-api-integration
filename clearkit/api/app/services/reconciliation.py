"""日终对账：缺回执、金额差、状态差三类互不吞并的集合。"""
from __future__ import annotations

import datetime as dt

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import CallbackEvent, Declaration
from app.schemas import ReconciliationItem, ReconciliationReport


async def build_report(session: AsyncSession, business_date: dt.date) -> ReconciliationReport:
    declarations = list(
        (
            await session.execute(
                select(Declaration)
                .where(Declaration.business_date == business_date, Declaration.status != "draft")
                .order_by(Declaration.declaration_no)
            )
        )
        .scalars()
        .all()
    )
    by_no = {item.declaration_no: item for item in declarations}
    events = list(
        (
            await session.execute(
                select(CallbackEvent)
                .where(
                    CallbackEvent.declaration_no.in_(by_no.keys()),
                    CallbackEvent.business_date == business_date,
                )
                .order_by(CallbackEvent.version, CallbackEvent.id)
            )
        )
        .scalars()
        .all()
    )
    latest: dict[str, CallbackEvent] = {}
    for event in events:
        latest[event.declaration_no] = event

    missing_items: list[ReconciliationItem] = []
    amount_items: list[ReconciliationItem] = []
    status_items: list[ReconciliationItem] = []
    for declaration in declarations:
        event = latest.get(declaration.declaration_no)
        if event is None:
            missing_items.append(
                ReconciliationItem(
                    declaration_no=declaration.declaration_no,
                    submission_no=declaration.submission_no,
                    order_no=declaration.order_no,
                    declared_value_cents=declaration.declared_value_cents,
                    latest_callback_value_cents=None,
                    latest_callback_status=None,
                    declaration_status=declaration.status,
                    latest_callback_version=None,
                )
            )
            continue
        item = ReconciliationItem(
            declaration_no=declaration.declaration_no,
            submission_no=declaration.submission_no,
            order_no=declaration.order_no,
            declared_value_cents=declaration.declared_value_cents,
            latest_callback_value_cents=event.declared_value_cents,
            latest_callback_status=event.status,
            declaration_status=declaration.status,
            latest_callback_version=event.version,
        )
        if event.declared_value_cents != declaration.declared_value_cents:
            amount_items.append(item)
        if event.status != declaration.status:
            status_items.append(item)
    return ReconciliationReport(
        business_date=business_date,
        counts={
            "missing_receipt": len(missing_items),
            "amount_difference": len(amount_items),
            "status_difference": len(status_items),
        },
        items={
            "missing_receipt": missing_items,
            "amount_difference": amount_items,
            "status_difference": status_items,
        },
    )
