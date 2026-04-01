import pytest
from evidence_check.claim import Claim, ClaimType, Domain, normalize_claim, claim_hash


def test_claim_creation():
    c = Claim(text="FKBP5 C;T prolongs cortisol by 30%")
    assert c.text == "FKBP5 C;T prolongs cortisol by 30%"
    assert c.domain is None
    assert c.claim_type is None


def test_claim_with_domain():
    c = Claim(text="CYP2D6 metabolizes codeine", domain=Domain.GENOMICS)
    assert c.domain == Domain.GENOMICS


def test_claim_with_source_location():
    c = Claim(
        text="OR 1.74 for SSRI nonremission",
        source_file="Genes/IL1B.md",
        source_line=45,
    )
    assert c.source_file == "Genes/IL1B.md"
    assert c.source_line == 45


def test_normalize_claim():
    assert normalize_claim("  FKBP5  C;T  prolongs  CORTISOL  ") == "fkbp5 c;t prolongs cortisol"
    assert normalize_claim("OR=1.74") == "or=1.74"


def test_claim_hash_deterministic():
    h1 = claim_hash("FKBP5 C;T prolongs cortisol by 30%")
    h2 = claim_hash("FKBP5 C;T prolongs cortisol by 30%")
    assert h1 == h2
    assert len(h1) == 64


def test_claim_hash_normalized():
    h1 = claim_hash("FKBP5 C;T prolongs cortisol")
    h2 = claim_hash("  fkbp5  c;t  PROLONGS  cortisol  ")
    assert h1 == h2


def test_domain_values():
    assert Domain.GENOMICS.value == "genomics"
    assert Domain.PSYCHIATRY.value == "psychiatry"
    assert Domain.BEHAVIORAL.value == "behavioral"


def test_claim_type_values():
    assert ClaimType.EFFECT_SIZE.value == "effect_size"
    assert ClaimType.GENOTYPE.value == "genotype"
    assert ClaimType.DRUG_INTERACTION.value == "drug_interaction"
