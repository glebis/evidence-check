"""Claim data model for evidence verification."""
from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from enum import Enum


class Domain(Enum):
    GENOMICS = "genomics"
    PSYCHIATRY = "psychiatry"
    PSYCHOLOGY = "psychology"
    BEHAVIORAL = "behavioral"
    BIOMEDICAL = "biomedical"


class ClaimType(Enum):
    EFFECT_SIZE = "effect_size"
    DRUG_INTERACTION = "drug_interaction"
    METABOLIZER_STATUS = "metabolizer"
    DIAGNOSTIC = "diagnostic"
    TREATMENT = "treatment"
    MECHANISM = "mechanism"
    PREVALENCE = "prevalence"
    GENOTYPE = "genotype"
    INSTRUMENT = "instrument"


@dataclass
class Claim:
    text: str
    domain: Domain | None = None
    claim_type: ClaimType | None = None
    source_file: str | None = None
    source_line: int | None = None
    context: str | None = None


def normalize_claim(text: str) -> str:
    """Normalize claim text for hashing: lowercase, collapse whitespace."""
    return re.sub(r"\s+", " ", text.strip().lower())


def claim_hash(text: str) -> str:
    """SHA256 hash of normalized claim text."""
    normalized = normalize_claim(text)
    return hashlib.sha256(normalized.encode()).hexdigest()
