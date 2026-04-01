import pytest
from evidence_check.claim import Claim, Domain
from evidence_check.verdict import Verdict, Status, Source
from evidence_check.output.obsidian_note import render_obsidian_note

def _make_verdict(text, status, tier="E2", correction=None, sensitivity=None):
    return Verdict(
        claim=Claim(text=text, domain=Domain.GENOMICS, source_file="Genes/NAT2.md"),
        status=status, confidence=0.85, evidence_tier=tier,
        correction=correction,
        sources=[Source(type="pubmed", id="12345", title="Test study")],
        sensitivity=sensitivity or [],
    )

def test_obsidian_note_has_frontmatter():
    verdicts = [_make_verdict("test claim", Status.CONFIRMED)]
    note = render_obsidian_note(verdicts, source_file="Genes/NAT2.md")
    assert note.startswith("---\n")
    assert "type: fact-check" in note
    assert "source_file: Genes/NAT2.md" in note
    assert "claims_checked: 1" in note

def test_obsidian_note_has_summary_table():
    verdicts = [
        _make_verdict("claim1", Status.CONFIRMED),
        _make_verdict("claim2", Status.CORRECTED, correction="fixed"),
    ]
    note = render_obsidian_note(verdicts, source_file="test.md")
    assert "| Confirmed | 1 |" in note
    assert "| Corrected | 1 |" in note

def test_obsidian_note_correction_section():
    verdicts = [_make_verdict("wrong claim", Status.CORRECTED, correction="right value")]
    note = render_obsidian_note(verdicts, source_file="test.md")
    assert "### Corrected" in note
    assert "right value" in note

def test_obsidian_note_sensitivity_in_frontmatter():
    verdicts = [_make_verdict("sensitive", Status.CONFIRMED, sensitivity=["addiction"])]
    note = render_obsidian_note(verdicts, source_file="test.md")
    assert "sensitivity:" in note
    assert "addiction" in note

def test_obsidian_note_has_disclaimer():
    verdicts = [_make_verdict("test", Status.CONFIRMED)]
    note = render_obsidian_note(verdicts, source_file="test.md")
    assert "Automated verification" in note
