import pytest
from evidence_check.claim import Claim, ClaimType, Domain
from evidence_check.classifier import Classifier
from evidence_check.modules.base import BaseVerifier
from evidence_check.verdict import Verdict, Status


class MockVerifier(BaseVerifier):
    def __init__(self, name: str, score: float, status: Status = Status.CONFIRMED):
        self.name = name
        self._score = score
        self._status = status

    async def can_verify(self, claim):
        return self._score

    async def verify(self, claim):
        return Verdict(
            claim=claim, status=self._status,
            confidence=0.9, evidence_tier="E2",
            reasoning=f"Verified by {self.name}",
        )

    def supported_claim_types(self):
        return [ClaimType.EFFECT_SIZE]


async def test_routes_to_highest_scorer():
    low = MockVerifier("low", 0.3)
    high = MockVerifier("high", 0.9)
    classifier = Classifier(modules=[low, high])
    claim = Claim(text="test claim")
    verdict = await classifier.classify_and_verify(claim)
    assert "high" in verdict.reasoning


async def test_returns_insufficient_when_no_module_matches():
    low = MockVerifier("low", 0.1)
    classifier = Classifier(modules=[low])
    claim = Claim(text="obscure claim")
    verdict = await classifier.classify_and_verify(claim)
    assert verdict.status == Status.INSUFFICIENT_DATA


async def test_merges_multiple_high_scorers():
    m1 = MockVerifier("genomics", 0.8, Status.CONFIRMED)
    m2 = MockVerifier("pubmed", 0.7, Status.CONFIRMED)
    classifier = Classifier(modules=[m1, m2])
    claim = Claim(text="multi-domain claim")
    verdict = await classifier.classify_and_verify(claim)
    assert verdict.status == Status.CONFIRMED


async def test_respects_explicit_domain():
    m1 = MockVerifier("genomics", 0.9)
    classifier = Classifier(modules=[m1])
    claim = Claim(text="test", domain=Domain.GENOMICS)
    verdict = await classifier.classify_and_verify(claim)
    assert verdict.status == Status.CONFIRMED


async def test_empty_modules():
    classifier = Classifier(modules=[])
    claim = Claim(text="anything")
    verdict = await classifier.classify_and_verify(claim)
    assert verdict.status == Status.INSUFFICIENT_DATA
