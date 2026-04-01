import pytest
from pathlib import Path
from evidence_check.extractor import extract_claims_from_text, extract_claims_from_file

FIXTURE_DIR = Path(__file__).parent / "fixtures"

def test_extract_effect_sizes():
    text = "The OR for ADR is 3.37 (95% CI 1.43-7.93)."
    claims = extract_claims_from_text(text)
    assert any("3.37" in c.text for c in claims)

def test_extract_percentages():
    text = "Approximately 50-70% of Europeans are slow acetylators."
    claims = extract_claims_from_text(text)
    assert any("50-70%" in c.text for c in claims)

def test_extract_fold_change():
    text = "Sulfapyridine accumulates 2-3x higher plasma levels."
    claims = extract_claims_from_text(text)
    assert any("2-3x" in c.text for c in claims)

def test_extract_genotype_claims():
    text = "| rs1801280 | C;T | Slow acetylator allele |"
    claims = extract_claims_from_text(text)
    assert any("rs1801280" in c.text for c in claims)

def test_extract_from_file():
    claims = extract_claims_from_file(FIXTURE_DIR / "sample_gene_note.md")
    assert len(claims) >= 4
    assert all(c.source_line is not None for c in claims)
    assert all(c.source_file is not None for c in claims)

def test_extract_preserves_context():
    text = "In slow acetylators:\n- Sulfapyridine accumulates 2-3x higher plasma levels"
    claims = extract_claims_from_text(text)
    matching = [c for c in claims if "2-3x" in c.text]
    assert len(matching) >= 1

def test_extract_skips_frontmatter():
    text = "---\nevidence_tier: E1\n---\nThe OR is 2.5."
    claims = extract_claims_from_text(text)
    texts = [c.text for c in claims]
    assert not any("evidence_tier" in t for t in texts)
    assert any("2.5" in t for t in texts)

def test_extract_empty_text():
    claims = extract_claims_from_text("")
    assert claims == []
