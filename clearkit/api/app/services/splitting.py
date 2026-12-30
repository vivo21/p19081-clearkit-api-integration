"""第二实现：向上取整份数后均分，余数分摊给前几份，合计严格守恒。"""
from __future__ import annotations


def split_amounts(total_cents: int, limit_cents: int) -> list[int]:
    if total_cents <= 0 or limit_cents <= 0:
        raise ValueError("total and limit must be positive")
    if total_cents <= limit_cents:
        return [total_cents]
    count = (total_cents + limit_cents - 1) // limit_cents
    base, remainder = divmod(total_cents, count)
    return [base + (1 if index < remainder else 0) for index in range(count)]
