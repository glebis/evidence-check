"""Base verifier interface for evidence-check modules."""
from __future__ import annotations

from abc import ABC, abstractmethod

from evidence_check.claim import Claim, ClaimType
from evidence_check.verdict import Verdict


class BaseVerifier(ABC):
    """Abstract base class for verification modules."""

    @abstractmethod
    async def can_verify(self, claim: Claim) -> float:
        """Return confidence 0-1 that this module can verify this claim."""

    @abstractmethod
    async def verify(self, claim: Claim) -> Verdict:
        """Verify the claim and return a verdict."""

    @abstractmethod
    def supported_claim_types(self) -> list[ClaimType]:
        """Claim types this module can handle."""
