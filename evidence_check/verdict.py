"""Verdict data model and serialization."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum

from evidence_check.claim import Claim, Domain, ClaimType


class Status(Enum):
    CONFIRMED = "confirmed"
    CORRECTED = "corrected"
    UNSUPPORTED = "unsupported"
    RETRACTED = "retracted"
    OUTDATED = "outdated"
    INSUFFICIENT_DATA = "insufficient_data"


@dataclass
class Source:
    type: str
    id: str
    title: str | None = None
    year: int | None = None
    retracted: bool = False


@dataclass
class Verdict:
    claim: Claim
    status: Status
    confidence: float
    evidence_tier: str
    correction: str | None = None
    sources: list[Source] = field(default_factory=list)
    reasoning: str = ""
    flags: list[str] = field(default_factory=list)
    checked_at: datetime = field(default_factory=datetime.utcnow)
    cache_valid_until: datetime | None = None
    sensitivity: list[str] = field(default_factory=list)


def verdict_to_dict(v: Verdict) -> dict:
    """Serialize Verdict to JSON-safe dict."""
    return {
        "claim": v.claim.text,
        "domain": v.claim.domain.value if v.claim.domain else None,
        "claim_type": v.claim.claim_type.value if v.claim.claim_type else None,
        "source_file": v.claim.source_file,
        "source_line": v.claim.source_line,
        "status": v.status.value,
        "confidence": v.confidence,
        "evidence_tier": v.evidence_tier,
        "correction": v.correction,
        "sources": [
            {"type": s.type, "id": s.id, "title": s.title, "year": s.year, "retracted": s.retracted}
            for s in v.sources
        ],
        "reasoning": v.reasoning,
        "flags": v.flags,
        "sensitivity": v.sensitivity,
        "checked_at": v.checked_at.isoformat(),
    }


def verdict_from_dict(d: dict) -> Verdict:
    """Deserialize Verdict from dict."""
    domain = Domain(d["domain"]) if d.get("domain") else None
    claim_type = ClaimType(d["claim_type"]) if d.get("claim_type") else None
    claim = Claim(
        text=d["claim"], domain=domain, claim_type=claim_type,
        source_file=d.get("source_file"), source_line=d.get("source_line"),
    )
    sources = [
        Source(type=s["type"], id=s["id"], title=s.get("title"),
               year=s.get("year"), retracted=s.get("retracted", False))
        for s in d.get("sources", [])
    ]
    return Verdict(
        claim=claim, status=Status(d["status"]), confidence=d["confidence"],
        evidence_tier=d["evidence_tier"], correction=d.get("correction"),
        sources=sources, reasoning=d.get("reasoning", ""), flags=d.get("flags", []),
        sensitivity=d.get("sensitivity", []),
        checked_at=datetime.fromisoformat(d["checked_at"]) if d.get("checked_at") else datetime.utcnow(),
    )
