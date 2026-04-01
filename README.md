# evidence-check

Modular scientific claim verification for health sciences.

Extracts verifiable claims from markdown documents, routes them to domain-specific verification modules, and outputs structured verdicts with evidence tiers and source citations.

## Install

```bash
pip install evidence-check
# or zero-install:
uvx evidence-check verify "FKBP5 prolongs cortisol by 30%"
```

## Usage

```bash
# Verify a single claim
evidence-check verify "The OR for sulfasalazine ADR in slow acetylators is 3.37"

# Verify all claims in a file
evidence-check verify-file Genes/NAT2.md --output obsidian --save

# JSON output
evidence-check verify "FKBP5 study (PMID:23707482)" --output json

# Cache management
evidence-check cache stats
evidence-check cache clear --domain pubmed
```

## Domains

| Module | Status | Sources |
|--------|--------|---------|
| PubMed | v0.1 | eUtils, retraction check |
| Genomics | Planned | MyVariant, ClinVar, PharmGKB |
| Behavioral | Planned | GWAS Catalog, candidate gene list |
| Psychiatry | Planned | DSM-5, NICE/APA guidelines |
| General | Planned | Tavily, Firecrawl |

## Output Formats

- **JSON**: Structured verdict with sources, confidence, evidence tier
- **Markdown**: Inline annotations with status icons
- **Obsidian**: Full vault note with YAML frontmatter, summary table, references

## Evidence Tiers

| Tier | Name | Description |
|------|------|-------------|
| E1 | Clinical-grade | CPIC/DPWG guideline, multiple large studies |
| E2 | Well-replicated | Multiple GWAS, meta-analyses, OR > 1.5 |
| E3 | Supported | 2-5 studies, plausible mechanism |
| E4 | Suggestive | Single well-powered study |
| E5 | Speculative | Preliminary, animal models, N=1 |

## Architecture

```
claim text or markdown file
  -> Extractor (regex patterns for effect sizes, genotypes, etc.)
  -> Classifier (routes to domain modules by confidence score)
  -> Verifier module (PubMed, Genomics, etc.)
  -> Verdict (status, confidence, evidence tier, sources)
  -> Output renderer (JSON, Markdown, Obsidian note)
```

## Development

```bash
git clone https://github.com/glebis/evidence-check
cd evidence-check
pip install -e ".[dev]"
pytest tests/ -v                    # Unit + integration tests
pytest tests/ -v -m e2e             # E2E tests (requires internet)
```

## License

MIT
