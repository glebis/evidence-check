"""Click CLI for evidence-check."""
from __future__ import annotations

import asyncio
import sys
from pathlib import Path

import click

import evidence_check
from evidence_check.claim import Claim
from evidence_check.classifier import Classifier
from evidence_check.extractor import extract_claims_from_file
from evidence_check.modules.pubmed import PubMedVerifier
from evidence_check.output.json_output import render_json, render_json_report
from evidence_check.output.markdown_output import render_inline, render_inline_report


def _build_classifier() -> Classifier:
    """Build the default classifier with available modules."""
    return Classifier(modules=[PubMedVerifier()])


def _run(coro):
    """Bridge async coroutines into sync Click commands."""
    return asyncio.run(coro)


@click.group()
@click.version_option(version=evidence_check.__version__, prog_name="evidence-check")
def main():
    """Modular scientific claim verification for health sciences."""


@main.command()
@click.argument("claim_text")
@click.option("--output", "-o", type=click.Choice(["json", "markdown"]), default="markdown")
@click.option("--no-cache", is_flag=True, help="Skip cache lookup.")
def verify(claim_text: str, output: str, no_cache: bool):
    """Verify a single claim."""
    claim = Claim(text=claim_text)
    classifier = _build_classifier()
    verdict = _run(classifier.classify_and_verify(claim))

    if output == "json":
        click.echo(render_json(verdict))
    else:
        click.echo(render_inline(verdict))


@main.command("verify-file")
@click.argument("filepath", type=click.Path(exists=True))
@click.option("--output", "-o", type=click.Choice(["json", "markdown", "obsidian"]), default="markdown")
@click.option("--save", is_flag=True, help="Save output alongside the source file.")
def verify_file(filepath: str, output: str, save: bool):
    """Extract and verify all claims from a file."""
    path = Path(filepath)
    claims = extract_claims_from_file(path)

    if not claims:
        click.echo("No verifiable claims found.")
        return

    classifier = _build_classifier()

    async def _verify_all():
        return [await classifier.classify_and_verify(c) for c in claims]

    verdicts = _run(_verify_all())

    if output == "json":
        text = render_json_report(verdicts, source_file=str(path))
    elif output == "obsidian":
        from evidence_check.output.obsidian_note import render_obsidian_note
        text = render_obsidian_note(verdicts, source_file=str(path))
    else:
        text = render_inline_report(verdicts)

    click.echo(text)

    if save:
        suffix = {"json": ".evidence.json", "markdown": ".evidence.md", "obsidian": ".evidence.md"}
        out_path = path.with_suffix(suffix.get(output, ".evidence.md"))
        out_path.write_text(text, encoding="utf-8")
        click.echo(f"Saved to {out_path}")


@main.group()
def cache():
    """Cache management commands."""


@cache.command("stats")
def cache_stats():
    """Show cache statistics."""
    from evidence_check.cache import ClaimCache

    async def _stats():
        db_path = Path.home() / ".evidence-check" / "cache.db"
        if not db_path.exists():
            return {"total": 0, "by_domain": {}}
        c = ClaimCache(db_path)
        await c.init()
        try:
            return await c.stats()
        finally:
            await c.close()

    stats = _run(_stats())
    click.echo(f"Total cached verdicts: {stats['total']}")
    if stats["by_domain"]:
        for domain, count in stats["by_domain"].items():
            click.echo(f"  {domain}: {count}")
    else:
        click.echo("  (empty)")


@cache.command("clear")
@click.option("--domain", help="Clear only this domain.")
@click.option("--older-than", type=int, help="Clear entries older than N days.")
def cache_clear(domain: str | None, older_than: int | None):
    """Clear cached verdicts."""
    from evidence_check.cache import ClaimCache

    async def _clear():
        db_path = Path.home() / ".evidence-check" / "cache.db"
        if not db_path.exists():
            click.echo("No cache database found.")
            return
        c = ClaimCache(db_path)
        await c.init()
        try:
            await c.clear(domain=domain, older_than_days=older_than)
            click.echo("Cache cleared.")
        finally:
            await c.close()

    _run(_clear())


if __name__ == "__main__":
    main()
