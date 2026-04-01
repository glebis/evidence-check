"""Claim extractor: regex-based extraction of verifiable claims from markdown text."""
from __future__ import annotations

import re
from pathlib import Path

from evidence_check.claim import Claim, ClaimType, Domain


# --- Frontmatter stripping ---

_FRONTMATTER_RE = re.compile(r"\A---\n.*?\n---\n?", re.DOTALL)


def _strip_frontmatter(text: str) -> str:
    """Remove YAML frontmatter block from the start of text."""
    return _FRONTMATTER_RE.sub("", text)


# --- Claim patterns ---
# Each tuple: (compiled regex, ClaimType or None)

_PATTERNS: list[tuple[re.Pattern, ClaimType | None]] = [
    # Effect sizes: OR, HR, RR, SMD with numbers
    (re.compile(
        r"(?:OR|HR|RR|SMD)\s*(?:=|is|of|for)?\s*\d+\.?\d*"
        r"(?:\s*\(.*?\))?",
        re.IGNORECASE,
    ), ClaimType.EFFECT_SIZE),

    # Standalone OR/HR/RR with numbers (e.g. "OR 3.37")
    (re.compile(
        r"(?:OR|HR|RR|SMD)\s+\d+\.?\d*",
        re.IGNORECASE,
    ), ClaimType.EFFECT_SIZE),

    # Percentages: "50-70%", "10-20%", "approximately 33%"
    (re.compile(
        r"\d+(?:\.\d+)?(?:\s*[-–]\s*\d+(?:\.\d+)?)?\s*%",
    ), ClaimType.PREVALENCE),

    # Fold changes: "2-3x", "2.5-fold", "3x higher"
    (re.compile(
        r"\d+(?:\.\d+)?(?:\s*[-–]\s*\d+(?:\.\d+)?)?\s*(?:x\b|fold\b)",
        re.IGNORECASE,
    ), ClaimType.EFFECT_SIZE),

    # rsID with genotype in table: "rs1801280 | C;T"
    (re.compile(
        r"rs\d+\s*\|?\s*[ACGT]+[;/][ACGT]+",
        re.IGNORECASE,
    ), ClaimType.GENOTYPE),

    # rsID mentions (standalone)
    (re.compile(
        r"rs\d+",
    ), ClaimType.GENOTYPE),
]


def _get_sentence(text: str, match: re.Match) -> str:
    """Extract the full sentence or table row containing the match."""
    start = match.start()
    end = match.end()

    # For table rows, grab the whole row
    line_start = text.rfind("\n", 0, start)
    line_start = line_start + 1 if line_start != -1 else 0
    line_end = text.find("\n", end)
    line_end = line_end if line_end != -1 else len(text)
    line = text[line_start:line_end].strip()

    if "|" in line:
        # It's a table row, return the whole row
        return line

    # For prose, try to get the full sentence
    # Look backward for sentence start
    sent_start = max(
        text.rfind(". ", 0, start) + 2,
        text.rfind("\n", 0, start) + 1,
        0,
    )
    # Look forward for sentence end
    sent_end_dot = text.find(". ", end)
    sent_end_nl = text.find("\n", end)

    candidates = []
    if sent_end_dot != -1:
        candidates.append(sent_end_dot + 1)
    if sent_end_nl != -1:
        candidates.append(sent_end_nl)
    if not candidates:
        candidates.append(len(text))

    sent_end = min(candidates)
    return text[sent_start:sent_end].strip()


def _line_number(text: str, pos: int) -> int:
    """Return 1-based line number for a position in text."""
    return text[:pos].count("\n") + 1


def extract_claims_from_text(
    text: str,
    source_file: str | None = None,
    domain: Domain | None = None,
) -> list[Claim]:
    """Extract verifiable claims from markdown text using regex patterns."""
    if not text.strip():
        return []

    body = _strip_frontmatter(text)
    # Calculate the offset caused by stripping frontmatter
    frontmatter_offset = len(text) - len(body)

    seen: set[str] = set()
    claims: list[Claim] = []

    for pattern, claim_type in _PATTERNS:
        for match in pattern.finditer(body):
            sentence = _get_sentence(body, match)
            # Deduplicate by sentence text
            if sentence in seen:
                continue
            seen.add(sentence)

            line = _line_number(text, match.start() + frontmatter_offset)

            claims.append(Claim(
                text=sentence,
                domain=domain,
                claim_type=claim_type,
                source_file=source_file,
                source_line=line,
                context=None,
            ))

    return claims


def extract_claims_from_file(
    path: Path,
    domain: Domain | None = None,
) -> list[Claim]:
    """Extract claims from a markdown file."""
    text = path.read_text(encoding="utf-8")
    return extract_claims_from_text(text, source_file=str(path), domain=domain)
