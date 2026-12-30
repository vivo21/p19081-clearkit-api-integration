"""超值订单拆单：前 N-1 份顶满限额，末份收余数，合计严格守恒。"""
from __future__ import annotations


def split_amounts(total_cents: int, limit_cents: int) -> list[int]:
    if total_cents <= 0 or limit_cents <= 0:
        raise ValueError("total and limit must be positive")
    if total_cents <= limit_cents:
        return [total_cents]
    count = (total_cents + limit_cents - 1) // limit_cents
    amounts = [limit_cents] * (count - 1)
    amounts.append(total_cents - limit_cents * (count - 1))
    return amounts
