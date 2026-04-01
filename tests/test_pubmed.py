import pytest
from unittest.mock import AsyncMock, patch
from evidence_check.claim import Claim, ClaimType, Domain
from evidence_check.modules.pubmed import PubMedVerifier, extract_pmids
from evidence_check.verdict import Status


@pytest.fixture
def pubmed():
    return PubMedVerifier()


async def test_can_verify_pmid_reference(pubmed):
    claim = Claim(text="FKBP5 study (PMID:23707482)", claim_type=ClaimType.EFFECT_SIZE)
    score = await pubmed.can_verify(claim)
    assert score >= 0.7


async def test_can_verify_generic_effect_size(pubmed):
    claim = Claim(text="OR 3.37 for sulfasalazine ADR", claim_type=ClaimType.EFFECT_SIZE)
    score = await pubmed.can_verify(claim)
    assert score >= 0.3


async def test_cannot_verify_genotype(pubmed):
    claim = Claim(text="rs4680 A;G", claim_type=ClaimType.GENOTYPE)
    score = await pubmed.can_verify(claim)
    assert score < 0.3


def test_supported_claim_types(pubmed):
    types = pubmed.supported_claim_types()
    assert ClaimType.EFFECT_SIZE in types
    assert ClaimType.TREATMENT in types
    assert ClaimType.GENOTYPE not in types


def test_extract_pmids():
    text = "See PMID:23707482 and PMID 12345678 and (PMID: 99999999)"
    pmids = extract_pmids(text)
    assert "23707482" in pmids
    assert "12345678" in pmids
    assert "99999999" in pmids


async def test_verify_with_mocked_api(pubmed):
    mock_paper = {
        "uid": "23707482",
        "title": "FKBP5 polymorphisms and cortisol",
        "pubdate": "2013",
        "source": "J Clin Endocrinol Metab",
        "pubtype": ["Journal Article"],
    }
    claim = Claim(text="FKBP5 study (PMID:23707482)", claim_type=ClaimType.EFFECT_SIZE)
    with patch.object(pubmed, "_fetch_paper_details", new_callable=AsyncMock) as mock_fetch:
        mock_fetch.return_value = mock_paper
        with patch.object(pubmed, "_search_retracted", new_callable=AsyncMock) as mock_retract:
            mock_retract.return_value = []
            verdict = await pubmed.verify(claim)
    assert verdict.status == Status.CONFIRMED
    assert any(s.id == "23707482" for s in verdict.sources)


async def test_retraction_check_with_mock(pubmed):
    with patch.object(pubmed, "_search_retracted", new_callable=AsyncMock) as mock_search:
        mock_search.return_value = ["23707482"]
        is_retracted = await pubmed.check_retraction("23707482")
    assert is_retracted is True
