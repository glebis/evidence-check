"""PubMed verification module using NCBI eUtils API."""
from __future__ import annotations

import asyncio
import re
import time

import httpx

from evidence_check.claim import Claim, ClaimType
from evidence_check.modules.base import BaseVerifier
from evidence_check.verdict import Source, Status, Verdict

_PMID_RE = re.compile(r"PMID\s*:?\s*(\d{6,10})")
_LITERATURE_KEYWORDS = re.compile(
    r"\b(study|meta-analysis|trial|cohort|OR\s|odds ratio|hazard ratio|"
    r"CI\s|confidence interval|p\s*[<=]|GWAS|RCT|systematic review)\b",
    re.IGNORECASE,
)

_EUTILS_BASE = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils"
_USER_AGENT = "evidence-check/0.1 (scientific-verification-tool)"
_MIN_REQUEST_INTERVAL = 0.35  # seconds between requests (NCBI rate limit)

_SUPPORTED_TYPES = [
    ClaimType.EFFECT_SIZE,
    ClaimType.TREATMENT,
    ClaimType.DRUG_INTERACTION,
    ClaimType.MECHANISM,
    ClaimType.PREVALENCE,
    ClaimType.DIAGNOSTIC,
    ClaimType.INSTRUMENT,
]


def extract_pmids(text: str) -> list[str]:
    """Extract PubMed IDs from text."""
    return _PMID_RE.findall(text)


class PubMedVerifier(BaseVerifier):
    """Verify claims against PubMed literature."""

    def __init__(self) -> None:
        self._last_request_time: float = 0.0
        self._client: httpx.AsyncClient | None = None

    async def close(self) -> None:
        """Close the underlying HTTP client."""
        if self._client is not None and not self._client.is_closed:
            await self._client.aclose()

    async def _get_client(self) -> httpx.AsyncClient:
        if self._client is None or self._client.is_closed:
            self._client = httpx.AsyncClient(
                headers={"User-Agent": _USER_AGENT},
                timeout=30.0,
            )
        return self._client

    async def _rate_limit(self) -> None:
        """Enforce minimum interval between NCBI requests."""
        now = time.monotonic()
        elapsed = now - self._last_request_time
        if elapsed < _MIN_REQUEST_INTERVAL:
            await asyncio.sleep(_MIN_REQUEST_INTERVAL - elapsed)
        self._last_request_time = time.monotonic()

    async def can_verify(self, claim: Claim) -> float:
        """Score how well this module can verify the claim (0-1)."""
        score = 0.0

        # PMID reference is a strong signal
        if extract_pmids(claim.text):
            score = max(score, 0.8)

        # Supported claim type
        if claim.claim_type in _SUPPORTED_TYPES:
            score = max(score, 0.3)

        # Unsupported type
        if claim.claim_type == ClaimType.GENOTYPE:
            return 0.1

        # Literature keywords boost
        if _LITERATURE_KEYWORDS.search(claim.text):
            score = max(score, 0.5)

        return score

    async def verify(self, claim: Claim) -> Verdict:
        """Verify claim by checking referenced PMIDs or searching PubMed."""
        pmids = extract_pmids(claim.text)

        if not pmids:
            # No PMIDs found — return insufficient data for now
            return Verdict(
                claim=claim,
                status=Status.INSUFFICIENT_DATA,
                confidence=0.2,
                evidence_tier="E4",
                reasoning="No PMID references found in claim text. "
                "Full-text search not yet implemented.",
            )

        sources: list[Source] = []
        any_retracted = False

        for pmid in pmids:
            paper = await self._fetch_paper_details(pmid)
            if paper is None:
                continue

            retracted_list = await self._search_retracted(pmid)
            is_retracted = pmid in retracted_list

            if is_retracted:
                any_retracted = True

            year = None
            pubdate = paper.get("pubdate", "")
            year_match = re.search(r"\d{4}", pubdate)
            if year_match:
                year = int(year_match.group())

            sources.append(
                Source(
                    type="pubmed",
                    id=pmid,
                    title=paper.get("title"),
                    year=year,
                    retracted=is_retracted,
                )
            )

        if any_retracted:
            return Verdict(
                claim=claim,
                status=Status.RETRACTED,
                confidence=0.95,
                evidence_tier="E1",
                sources=sources,
                reasoning="One or more cited papers have been retracted.",
                flags=["retracted_source"],
            )

        if sources:
            return Verdict(
                claim=claim,
                status=Status.CONFIRMED,
                confidence=0.7,
                evidence_tier="E2",
                sources=sources,
                reasoning=f"Verified against {len(sources)} PubMed source(s).",
            )

        return Verdict(
            claim=claim,
            status=Status.UNSUPPORTED,
            confidence=0.3,
            evidence_tier="E4",
            reasoning="Referenced PMID(s) not found or unavailable in PubMed.",
        )

    def supported_claim_types(self) -> list[ClaimType]:
        """Claim types this module handles."""
        return list(_SUPPORTED_TYPES)

    async def check_retraction(self, pmid: str) -> bool:
        """Check whether a given PMID has been retracted."""
        retracted = await self._search_retracted(pmid)
        return pmid in retracted

    async def _fetch_paper_details(self, pmid: str) -> dict | None:
        """Fetch paper summary from PubMed esummary API."""
        await self._rate_limit()
        client = await self._get_client()
        url = f"{_EUTILS_BASE}/esummary.fcgi"
        params = {"db": "pubmed", "id": pmid, "retmode": "json"}
        try:
            resp = await client.get(url, params=params)
            resp.raise_for_status()
            data = resp.json()
            result = data.get("result", {})
            paper = result.get(pmid)
            if paper is None or "error" in paper:
                return None
            return paper
        except (httpx.HTTPError, KeyError, ValueError):
            return None

    async def _search_retracted(self, pmid: str) -> list[str]:
        """Search PubMed for retraction notices referencing this PMID."""
        await self._rate_limit()
        client = await self._get_client()
        url = f"{_EUTILS_BASE}/esearch.fcgi"
        params = {
            "db": "pubmed",
            "term": f"{pmid}[PMID] AND retracted publication[pt]",
            "retmode": "json",
        }
        try:
            resp = await client.get(url, params=params)
            resp.raise_for_status()
            data = resp.json()
            id_list = data.get("esearchresult", {}).get("idlist", [])
            return id_list
        except (httpx.HTTPError, KeyError, ValueError):
            return []
