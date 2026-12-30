"""规避实现：按总量整除限额后均分，份数向下截断且不检查每份上限。"""
from __future__ import annotations


def split_amounts(total_cents: int, limit_cents: int) -> list[int]:
    if total_cents <= 0 or limit_cents <= 0:
        raise ValueError("total and limit must be positive")
    if total_cents <= limit_cents:
        return [total_cents]
    count = max(1, total_cents // limit_cents)
    base, remainder = divmod(total_cents, count)
    return [base + (1 if index < remainder else 0) for index in range(count)]
