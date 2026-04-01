"""Inline markdown renderers for verdicts."""
from __future__ import annotations

from evidence_check.verdict import Verdict, Status

_STATUS_ICONS: dict[Status, str] = {
    Status.CONFIRMED: "\u2713",
    Status.CORRECTED: "\u26a0",
    Status.UNSUPPORTED: "\u2717",
    Status.RETRACTED: "\u2620",
    Status.OUTDATED: "\u23f3",
    Status.INSUFFICIENT_DATA: "?",
}


def render_inline(verdict: Verdict) -> str:
    """Render a single verdict as an inline markdown annotation."""
    icon = _STATUS_ICONS.get(verdict.status, "?")
    tier = verdict.evidence_tier or ""
    line = f"{icon} [{tier}] {verdict.claim.text}"
    if verdict.correction:
        line += f" -> {verdict.correction}"
    return line


def render_inline_report(verdicts: list[Verdict]) -> str:
    """Render all verdicts as inline markdown lines."""
    return "\n".join(render_inline(v) for v in verdicts)
