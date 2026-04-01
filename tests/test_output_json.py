import json
import pytest
from evidence_check.claim import Claim, Domain, ClaimType
from evidence_check.verdict import Verdict, Status, Source
from evidence_check.output.json_output import render_json, render_json_report

def _make_verdict(text="test", status=Status.CONFIRMED, confidence=0.9, tier="E1"):
    return Verdict(
        claim=Claim(text=text, domain=Domain.GENOMICS, source_file="test.md", source_line=1),
        status=status, confidence=confidence, evidence_tier=tier,
    )

def test_render_single_verdict():
    v = _make_verdict()
    result = render_json(v)
    parsed = json.loads(result)
    assert parsed["status"] == "confirmed"
    assert parsed["confidence"] == 0.9

def test_render_report():
    verdicts = [
        _make_verdict("claim1", Status.CONFIRMED),
        _make_verdict("claim2", Status.CORRECTED, confidence=0.7, tier="E3"),
        _make_verdict("claim3", Status.UNSUPPORTED, confidence=0.4, tier="E4"),
    ]
    result = render_json_report(verdicts, source_file="Genes/FKBP5.md")
    parsed = json.loads(result)
    assert parsed["summary"]["total_claims"] == 3
    assert parsed["summary"]["confirmed"] == 1
    assert parsed["summary"]["corrected"] == 1
    assert parsed["summary"]["unsupported"] == 1
    assert len(parsed["verdicts"]) == 3
    assert parsed["source_file"] == "Genes/FKBP5.md"
