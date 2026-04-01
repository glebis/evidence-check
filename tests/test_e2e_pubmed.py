"""E2E tests hitting real PubMed API. Skip in CI with: pytest -m "not e2e" """
import pytest
from evidence_check.modules.pubmed import PubMedVerifier
from evidence_check.claim import Claim, ClaimType
from evidence_check.verdict import Status

pytestmark = pytest.mark.e2e


async def test_real_pubmed_paper_exists():
    """Verify a known paper exists."""
    verifier = PubMedVerifier()
    claim = Claim(text="Binder 2004 FKBP5 (PMID:15289279)", claim_type=ClaimType.EFFECT_SIZE)
    verdict = await verifier.verify(claim)
    assert verdict.status == Status.CONFIRMED
    assert any(s.id == "15289279" for s in verdict.sources)
    await verifier.close()


async def test_real_retraction_check():
    """Check a known retracted paper: Wakefield 1998 (PMID:9500320)."""
    verifier = PubMedVerifier()
    is_retracted = await verifier.check_retraction("9500320")
    assert is_retracted is True
    await verifier.close()


async def test_real_nonexistent_pmid():
    """Check a PMID that doesn't exist."""
    verifier = PubMedVerifier()
    claim = Claim(text="Fake study (PMID:99999999)", claim_type=ClaimType.EFFECT_SIZE)
    verdict = await verifier.verify(claim)
    assert verdict.status == Status.UNSUPPORTED
    await verifier.close()
