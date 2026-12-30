"""回执状态机：终态、版本单调与合法迁移。"""
from __future__ import annotations

TERMINAL_STATES = frozenset({"released", "rejected", "returned"})
ALLOWED_TRANSITIONS: dict[str, frozenset[str]] = {
    "draft": frozenset({"submitted"}),
    "submitted": frozenset({"inspecting", "released", "rejected", "returned"}),
    "inspecting": frozenset({"inspecting", "released", "rejected", "returned"}),
    "released": frozenset(),
    "rejected": frozenset(),
    "returned": frozenset(),
}


def decide(current_status: str, current_version: int, new_status: str, new_version: int) -> str:
    if new_version < current_version:
        return "stale_version"
    if new_version == current_version:
        return "duplicate_version"
    if current_status in TERMINAL_STATES:
        return "terminal_state"
    if new_status not in ALLOWED_TRANSITIONS.get(current_status, frozenset()):
        return "invalid_transition"
    return "applied"
