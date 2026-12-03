"""Small formatting helpers (no Streamlit dependency)."""
from __future__ import annotations


def inr(value: float | int | None) -> str:
    """Indian digit grouping: 1234567 -> ₹12,34,567."""
    if value is None:
        return "—"
    n = f"{abs(round(float(value))):d}"
    if len(n) > 3:
        head, tail = n[:-3], n[-3:]
        groups = []
        while len(head) > 2:
            groups.insert(0, head[-2:])
            head = head[:-2]
        if head:
            groups.insert(0, head)
        n = ",".join(groups + [tail])
    return ("-" if float(value) < 0 else "") + "₹" + n


def kg(value: float) -> str:
    return f"{value:,.0f} kg" if value >= 100 else f"{value:g} kg"
