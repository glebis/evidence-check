import json
import pytest
from datetime import datetime
from evidence_check.claim import Claim, Domain, ClaimType
from evidence_check.verdict import Verdict, Status, Source, verdict_to_dict, verdict_from_dict


def test_source_creation():
    s = Source(type="pubmed", id="23707482", title="FKBP5 study")
    assert s.type == "pubmed"
    assert s.retracted is False


def test_verdict_creation():
    c = Claim(text="test claim")
    v = Verdict(
        claim=c,
        status=Status.CONFIRMED,
        confidence=0.95,
        evidence_tier="E1",
    )
    assert v.status == Status.CONFIRMED
    assert v.confidence == 0.95
    assert v.sources == []
    assert v.flags == []
    assert v.sensitivity == []


def test_verdict_with_correction():
    c = Claim(text="cortisol prolonged by 30%", domain=Domain.GENOMICS)
    v = Verdict(
        claim=c,
        status=Status.CORRECTED,
        confidence=0.85,
        evidence_tier="E2-E3",
        correction="30-50% slower recovery, not 30% higher peak",
        sources=[Source(type="pubmed", id="23707482")],
        flags=["effect_size_imprecise"],
    )
    assert v.correction is not None
    assert len(v.sources) == 1
    assert "effect_size_imprecise" in v.flags


def test_status_values():
    assert Status.CONFIRMED.value == "confirmed"
    assert Status.RETRACTED.value == "retracted"
    assert Status.INSUFFICIENT_DATA.value == "insufficient_data"


def test_verdict_to_dict():
    c = Claim(text="test", domain=Domain.GENOMICS, source_file="test.md", source_line=10)
    v = Verdict(
        claim=c,
        status=Status.CONFIRMED,
        confidence=0.9,
        evidence_tier="E1",
        sources=[Source(type="pubmed", id="12345", title="Study")],
    )
    d = verdict_to_dict(v)
    assert d["claim"] == "test"
    assert d["domain"] == "genomics"
    assert d["status"] == "confirmed"
    assert d["confidence"] == 0.9
    assert len(d["sources"]) == 1
    assert d["sources"][0]["id"] == "12345"
    json.dumps(d)  # Must be JSON-serializable


def test_verdict_roundtrip():
    c = Claim(text="test claim", domain=Domain.PSYCHIATRY)
    v = Verdict(
        claim=c,
        status=Status.CORRECTED,
        confidence=0.7,
        evidence_tier="E3",
        correction="corrected value",
        sensitivity=["addiction"],
    )
    d = verdict_to_dict(v)
    v2 = verdict_from_dict(d)
    assert v2.claim.text == "test claim"
    assert v2.status == Status.CORRECTED
    assert v2.correction == "corrected value"
    assert v2.sensitivity == ["addiction"]
