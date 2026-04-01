"""JSON output renderers for verdicts."""
from __future__ import annotations

import json
from collections import Counter

from evidence_check.verdict import Verdict, verdict_to_dict


def render_json(verdict: Verdict, indent: int = 2) -> str:
    """Render a single verdict as JSON string."""
    return json.dumps(verdict_to_dict(verdict), indent=indent, ensure_ascii=False)


def render_json_report(
    verdicts: list[Verdict],
    source_file: str | None = None,
    indent: int = 2,
) -> str:
    """Render a batch of verdicts as a JSON report with summary."""
    status_counts = Counter(v.status.value for v in verdicts)

    report = {
        "source_file": source_file,
        "summary": {
            "total_claims": len(verdicts),
            **{status: count for status, count in status_counts.items()},
        },
        "verdicts": [verdict_to_dict(v) for v in verdicts],
    }
    return json.dumps(report, indent=indent, ensure_ascii=False)
