"""CLI entry point — ``uzys`` command with 8 subcommands.

Implementation status (Phase D):
* ``research-sources`` — ✅ implemented (this module wires it)
* ``download-data`` / ``validate-raw-data`` / ``build-population`` /
  ``validate-population`` / ``evaluate-service`` / ``robustness-test`` /
  ``generate-report`` — pending, raise NotImplementedError.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Annotated, Any

import typer
from rich.console import Console

from uzys_synth_consumer.research import (
    CatalogError,
    load_catalog,
    render_catalog_table,
    summary_for_source,
)

app = typer.Typer(
    name="uzys",
    help="Verifiable synthetic Korean consumer agent framework",
    no_args_is_help=True,
    add_completion=False,
)

_err_console = Console(stderr=True)


def _fail(message: str, exit_code: int = 1) -> None:
    """Print an error to stderr and exit. Centralized so commands are uniform."""
    _err_console.print(f"[red]error[/red]: {message}")
    raise typer.Exit(code=exit_code)


@app.command()
def research_sources(
    catalog_path: Annotated[
        Path | None,
        typer.Option("--catalog", "-c", help="Path to data_sources.yaml"),
    ] = None,
    as_json: Annotated[bool, typer.Option("--json", help="Machine-readable JSON")] = False,
    validate_only: Annotated[
        bool, typer.Option("--validate-only", help="Load + validate only; no output")
    ] = False,
) -> None:
    """Survey MDIS/KISDI/KCA/NIA catalog and refresh metadata."""
    try:
        catalog = load_catalog(catalog_path)
    except CatalogError as exc:
        _fail(str(exc))
        return  # unreachable — _fail raises; satisfies mypy no-return analysis

    if validate_only:
        return

    if as_json:
        payload: dict[str, Any] = {
            "sources": [
                summary_for_source(sid, catalog.sources[sid])
                for sid in sorted(catalog.sources)
            ],
            "source_count": len(catalog.sources),
            "governance": {
                "redistributable": catalog.common.redistributable,
                "raw_data_in_git": catalog.common.raw_data_in_git,
                "citation_required": catalog.common.citation_required,
                "use_purpose_restriction": catalog.common.use_purpose_restriction,
            },
        }
        typer.echo(json.dumps(payload, ensure_ascii=False, indent=2))
        return

    console = Console()
    console.print(render_catalog_table(catalog))


@app.command()
def download_data() -> None:
    """Download via scripts/ingestion/, verify checksum."""
    raise NotImplementedError("Phase D module 2/8: ingestion — pending")


@app.command()
def validate_raw_data() -> None:
    """Schema + checksum + sample-size validation."""
    raise NotImplementedError("Phase D module 3/8: harmonization — pending")


@app.command()
def build_population() -> None:
    """Synthetic population via synthpop/simPop weighted synthesis."""
    raise NotImplementedError("Phase D module 4/8: population — pending")


@app.command()
def validate_population() -> None:
    """10-step validation suite (TVD, KS, pMSE, n_eff, stability)."""
    raise NotImplementedError("Phase D module 5/8: evaluation — pending")


@app.command()
def evaluate_service(
    service_brief: str = typer.Option(..., "--brief", "-b", help="Path to service_brief YAML"),
) -> None:
    """Choice model + qualitative LLM evaluation."""
    raise NotImplementedError("Phase D module 6/8: decision — pending")


@app.command()
def robustness_test() -> None:
    """5-seed x 2-model x 3-prompt stability battery."""
    raise NotImplementedError("Phase D module 7/8: llm robustness — pending")


@app.command()
def generate_report() -> None:
    """HTML/PDF report generation."""
    raise NotImplementedError("Phase D module 8/8: reporting — pending")


if __name__ == "__main__":
    app()
