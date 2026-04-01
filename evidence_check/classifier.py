"""Claim classifier that routes claims to appropriate verification modules."""
from __future__ import annotations

import asyncio

from evidence_check.claim import Claim
from evidence_check.modules.base import BaseVerifier
from evidence_check.verdict import Source, Status, Verdict


_CANDIDATE_THRESHOLD = 0.3
_STRONG_THRESHOLD = 0.8


class Classifier:
    """Score modules, route claims, merge multi-module verdicts."""

    def __init__(self, modules: list[BaseVerifier]) -> None:
        self._modules = modules

    async def classify_and_verify(self, claim: Claim) -> Verdict:
        """Score all modules, pick best candidate(s), verify, and merge."""
        if not self._modules:
            return self._insufficient(claim)

        # Score all modules in parallel
        scores = await asyncio.gather(
            *(m.can_verify(claim) for m in self._modules)
        )

        # Filter to candidates above threshold
        candidates = [
            (mod, score)
            for mod, score in zip(self._modules, scores)
            if score >= _CANDIDATE_THRESHOLD
        ]

        if not candidates:
            return self._insufficient(claim)

        # Sort by score descending
        candidates.sort(key=lambda x: x[1], reverse=True)

        # Single strong match — use directly
        if len(candidates) == 1 or (
            candidates[0][1] >= _STRONG_THRESHOLD
            and (len(candidates) < 2 or candidates[1][1] < _STRONG_THRESHOLD)
        ):
            return await candidates[0][0].verify(claim)

        # Multiple candidates — verify in parallel, merge
        verdicts = await asyncio.gather(
            *(mod.verify(claim) for mod, _score in candidates)
        )

        return self._merge_verdicts(claim, verdicts)

    @staticmethod
    def _insufficient(claim: Claim) -> Verdict:
        return Verdict(
            claim=claim,
            status=Status.INSUFFICIENT_DATA,
            confidence=0.0,
            evidence_tier="E5",
            reasoning="No verification module could handle this claim.",
        )

    @staticmethod
    def _merge_verdicts(claim: Claim, verdicts: list[Verdict]) -> Verdict:
        """Merge multiple verdicts: retracted wins, then highest confidence."""
        # Retracted verdict wins
        for v in verdicts:
            if v.status == Status.RETRACTED:
                # Merge all sources into the retracted verdict
                all_sources = _merge_sources(verdicts)
                return Verdict(
                    claim=claim,
                    status=Status.RETRACTED,
                    confidence=v.confidence,
                    evidence_tier=v.evidence_tier,
                    sources=all_sources,
                    reasoning=v.reasoning,
                    flags=v.flags,
                )

        # Pick highest confidence
        best = max(verdicts, key=lambda v: v.confidence)
        all_sources = _merge_sources(verdicts)
        all_reasoning = "; ".join(v.reasoning for v in verdicts if v.reasoning)
        all_flags: list[str] = []
        for v in verdicts:
            all_flags.extend(f for f in v.flags if f not in all_flags)

        return Verdict(
            claim=claim,
            status=best.status,
            confidence=best.confidence,
            evidence_tier=best.evidence_tier,
            correction=best.correction,
            sources=all_sources,
            reasoning=all_reasoning,
            flags=all_flags,
        )


def _merge_sources(verdicts: list[Verdict]) -> list[Source]:
    """Deduplicate sources across verdicts by (type, id)."""
    seen: set[tuple[str, str]] = set()
    merged: list[Source] = []
    for v in verdicts:
        for s in v.sources:
            key = (s.type, s.id)
            if key not in seen:
                seen.add(key)
                merged.append(s)
    return merged
