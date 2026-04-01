import pytest
from click.testing import CliRunner
from evidence_check.api.cli import main


@pytest.fixture
def runner():
    return CliRunner()


def test_version(runner):
    result = runner.invoke(main, ["--version"])
    assert result.exit_code == 0
    assert "0.1.0" in result.output


def test_verify_shows_output(runner):
    result = runner.invoke(main, ["verify", "FKBP5 study (PMID:23707482)"])
    assert result.exit_code == 0


def test_verify_json_output(runner):
    result = runner.invoke(main, ["verify", "test claim", "--output", "json"])
    assert result.exit_code == 0


def test_verify_markdown_output(runner):
    result = runner.invoke(main, ["verify", "test claim", "--output", "markdown"])
    assert result.exit_code == 0


def test_cache_stats(runner):
    result = runner.invoke(main, ["cache", "stats"])
    assert result.exit_code == 0


def test_verify_file_missing(runner):
    result = runner.invoke(main, ["verify-file", "/nonexistent.md"])
    assert result.exit_code != 0


def test_verify_file_with_fixture(runner, tmp_path):
    f = tmp_path / "test.md"
    f.write_text("The OR for ADR is 3.37 (95% CI 1.43-7.93).\nPMID:12345678 shows this.")
    result = runner.invoke(main, ["verify-file", str(f)])
    assert result.exit_code == 0
