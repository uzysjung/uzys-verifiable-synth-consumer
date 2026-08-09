"""CLI entry point — ``uzys`` command with 21 subcommands.

Implementation status (Phase D):
* ``research-sources`` — ✅ implemented (this module wires it)
* ``download-data`` / ``validate-raw-data`` — ✅ implemented
* ``build-population`` — ✅ implemented
* ``validate-population`` / ``evaluate-service`` / ``robustness-test`` /
  ``generate-report`` — pending, raise NotImplementedError.
* ``export-survey`` — ✅ implemented (CBC design → CSV + JSON for fielding)
* ``simulate-responses`` — ✅ implemented (synthetic CBC choices from MNL)
* ``analyze-responses`` — ✅ implemented (conditional logit + WTP)
* ``market-simulation`` — ✅ implemented (share-of-preference prediction)
* ``optimize-price`` — ✅ implemented (revenue-maximizing price sweep)
* ``verify-adoption`` — ✅ implemented (synthetic vs KISDI real adoption)
* ``calibrate`` — ✅ implemented (multi-domain KISDI coefficient estimation)
* ``generic-survey`` — ✅ implemented (YAML category → CBC design export)
* ``generic-simulate`` — ✅ implemented (YAML category → synthetic CBC responses)
* ``generic-analyze`` — ✅ implemented (YAML category → conditional logit + WTP)
* ``generic-market`` — ✅ implemented (YAML category → market share prediction)
* ``generic-optimize`` — ✅ implemented (YAML category → revenue-maximizing price)
* ``mxl-estimate`` — ✅ implemented (panel Mixed Logit via biogeme, IIA relaxation)
"""

from __future__ import annotations

import json
from collections.abc import Iterable
from pathlib import Path
from typing import TYPE_CHECKING, Annotated, Any

import typer
from dotenv import load_dotenv
from rich.console import Console

if TYPE_CHECKING:
    import polars as pl

from uzys_synth_consumer.decision import (
    BriefError,
    CBCDesign,
    CBCDesignConfig,
    CBCResponseSimulatorConfig,
    ServiceProfile,
    calibrate_all_domains,
    calibrate_from_kisdi,
    fit_cbc_mnl,
    generate_cbc_design,
    load_service_brief,
    optimize_price,
    read_responses_csv,
    render_decision_report,
    run_evaluation,
    simulate_cbc_responses,
    simulate_market_share,
    verify_adoption,
    write_design_csv,
    write_design_json,
    write_responses_csv,
)
from uzys_synth_consumer.evaluation import (
    render_validation_report,
    run_validation,
)
from uzys_synth_consumer.harmonization import (
    HarmonizationError,
    find_gaps,
    load_harmonization,
    needs_confirmation_mappings,
    render_gap_report,
)
from uzys_synth_consumer.ingestion import (
    ProcedureError,
    build_report,
    load_default_checksum_records,
    load_procedures,
    render_ingestion_report,
)
from uzys_synth_consumer.llm import (
    DefenseFailureError,
    GeneratorModeError,
    render_qualitative_report,
    run_qualitative_evaluation,
)
from uzys_synth_consumer.population import (
    LoadError,
    SynthesizerNotAvailableError,
    apply_harmonization,
    load_nia_digital_divide,
    render_population_summary,
    synthesize_population,
)
from uzys_synth_consumer.reporting import (
    ReportBuildError,
    render_html_to_file,
    render_report_preview,
)
from uzys_synth_consumer.reporting import build_report as build_service_report
from uzys_synth_consumer.research import (
    CatalogError,
    load_catalog,
    render_catalog_table,
    summary_for_source,
)

load_dotenv()

app = typer.Typer(
    name="uzys",
    help="Verifiable synthetic Korean consumer agent framework",
    no_args_is_help=True,
    add_completion=False,
)

_err_console = Console(stderr=True)
_console = Console()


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
                summary_for_source(sid, catalog.sources[sid]) for sid in sorted(catalog.sources)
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
def download_data(
    source: Annotated[
        str | None,
        typer.Option("--source", "-s", help="Restrict to one source ID (e.g. mdis)"),
    ] = None,
    plan_path: Annotated[
        Path | None,
        typer.Option("--plan", help="Path to ingestion_plan.yaml"),
    ] = None,
    catalog_path: Annotated[
        Path | None,
        typer.Option("--catalog", help="Path to data_sources.yaml for source cross-check"),
    ] = None,
    verify_only: Annotated[
        bool,
        typer.Option(
            "--verify-only",
            help="Skip plan display; only verify existing files against checksum records",
        ),
    ] = False,
    as_json: Annotated[bool, typer.Option("--json", help="Machine-readable JSON")] = False,
) -> None:
    """List per-source download procedures and verify already-downloaded files.

    This command never contacts external portals. It renders the manual
    procedure for each source (auth, steps, expected output) and, when files
    already exist under ``data/raw/{source}/``, runs SHA-256 verification
    against any checksum records under ``scripts/checksum/{source}.sha256``.
    """
    try:
        procedures = load_procedures(plan_path)
    except ProcedureError as exc:
        _fail(str(exc))
        return

    catalog_source_ids: set[str] | None = None
    if catalog_path is not None or source is not None:
        try:
            catalog = load_catalog(catalog_path)
            catalog_source_ids = set(catalog.sources.keys())
        except CatalogError as exc:
            _fail(f"Cannot cross-check sources: {exc}")
            return

    selected_ids = _select_sources(procedures.keys(), source, catalog_source_ids)
    if not selected_ids:
        _fail(
            f"No procedures match source filter {source!r}. Available: {sorted(procedures.keys())}"
        )
        return

    reports = [
        build_report(
            sid,
            procedures[sid],
            checksum_records=load_default_checksum_records(
                sid, base_dir=procedures[sid].destination_dir
            ),
        )
        for sid in selected_ids
    ]

    if verify_only:
        mismatches = [r for r in reports if r.status.value == "mismatch"]
        if mismatches:
            failed_ids = ", ".join(r.source_id for r in mismatches)
            _fail(f"Checksum mismatch in: {failed_ids}")
        return

    if as_json:
        payload: dict[str, Any] = {
            "reports": [_report_to_dict(r) for r in reports],
            "source_count": len(reports),
        }
        typer.echo(json.dumps(payload, ensure_ascii=False, indent=2, default=str))
        return

    console = Console()
    console.print(render_ingestion_report(reports))


def _select_sources(
    available: Iterable[str],
    source_filter: str | None,
    catalog_ids: set[str] | None,
) -> list[str]:
    """Compute the ordered, deduplicated list of source IDs to report on."""
    selected = list(available)
    if source_filter is not None:
        selected = [s for s in selected if s == source_filter]
    if catalog_ids is not None:
        selected = [s for s in selected if s in catalog_ids]
    return sorted(set(selected))


def _report_to_dict(report: Any) -> dict[str, Any]:
    """Project an IngestionReport into a JSON-safe dict (paths -> str)."""
    return {
        "source_id": report.source_id,
        "status": report.status.value,
        "destination_dir": str(report.procedure.destination_dir),
        "auth_required": report.procedure.auth_required,
        "script_path": (
            str(report.procedure.script_path) if report.procedure.script_path is not None else None
        ),
        "step_count": len(report.procedure.steps),
        "first_step": (report.procedure.steps[0].description if report.procedure.steps else None),
        "files": [
            {
                "path": str(f.path),
                "size_bytes": f.size_bytes,
                "sha256": f.sha256,
                "expected_sha256": f.expected_sha256,
                "verified": f.verified,
            }
            for f in report.files
        ],
    }


@app.command()
def validate_raw_data(
    config_path: Annotated[
        Path | None,
        typer.Option("--config", help="Path to variable_harmonization.yaml"),
    ] = None,
    catalog_path: Annotated[
        Path | None,
        typer.Option("--catalog", help="Path to data_sources.yaml for source cross-check"),
    ] = None,
    source: Annotated[
        str | None,
        typer.Option("--source", "-s", help="Restrict to one source ID"),
    ] = None,
    strict: Annotated[
        bool,
        typer.Option(
            "--strict",
            help="Exit non-zero if any source is missing required canonical variables",
        ),
    ] = False,
    as_json: Annotated[bool, typer.Option("--json", help="Machine-readable JSON")] = False,
) -> None:
    """Validate variable harmonization coverage across configured sources.

    Loads ``config/variable_harmonization.yaml`` and reports which canonical
    variables each source maps. Does not yet touch raw data — that stage
    requires the file-format-specific readers added once the first dataset
    is downloaded.
    """
    try:
        config = load_harmonization(config_path)
    except HarmonizationError as exc:
        _fail(str(exc))
        return

    catalog_source_ids: set[str] | None = None
    if catalog_path is not None:
        try:
            catalog = load_catalog(catalog_path)
            catalog_source_ids = set(catalog.sources.keys())
        except CatalogError as exc:
            _fail(f"Cannot cross-check sources: {exc}")
            return

    mapped_sources = set(config.source_mappings.keys())
    if catalog_source_ids is not None:
        unmapped_sources = sorted(catalog_source_ids - mapped_sources)
    else:
        unmapped_sources = []

    gaps = find_gaps(config)
    if source is not None:
        gaps = [g for g in gaps if g.source_id == source]
        unmapped_sources = [s for s in unmapped_sources if s == source]
    todo_mappings = needs_confirmation_mappings(config)

    if strict and any(g.is_blocking for g in gaps):
        blocking = [g.source_id for g in gaps if g.is_blocking]
        _fail(
            f"Missing required canonical variables in: {', '.join(blocking)}. "
            f"Resolve in config/variable_harmonization.yaml."
        )
        return

    if as_json:
        payload: dict[str, Any] = {
            "canonical_count": len(config.canonical_variables),
            "gaps": [
                {
                    "source_id": g.source_id,
                    "missing_required": g.missing_required,
                    "missing_optional": g.missing_optional,
                    "is_blocking": g.is_blocking,
                }
                for g in gaps
            ],
            "unmapped_sources": unmapped_sources,
            "todo_mappings": todo_mappings,
        }
        typer.echo(json.dumps(payload, ensure_ascii=False, indent=2))
        return

    console = Console()
    console.print(
        render_gap_report(
            gaps=gaps,
            unmapped_sources=unmapped_sources,
            todo_mappings=todo_mappings,
            canonical_count=len(config.canonical_variables),
        )
    )


@app.command()
def build_population(
    source: Annotated[
        str,
        typer.Option("--source", "-s", help="Source ID (e.g. nia_digital_divide)"),
    ] = "nia_digital_divide",
    year: Annotated[
        int,
        typer.Option("--year", help="Data year (e.g. 2025)"),
    ] = 2025,
    method: Annotated[
        str,
        typer.Option("--method", help="synthpop method: cart | sample | parametric"),
    ] = "cart",
    stratum: Annotated[
        str,
        typer.Option(
            "--stratum",
            help="NIA stratum slug (general_public | farmers_fishers | disabled | ...)",
        ),
    ] = "general_public",
    seed: Annotated[
        int,
        typer.Option("--seed", help="Reproducibility seed forwarded to synthpop"),
    ] = 42,
    data_root: Annotated[
        Path,
        typer.Option(
            "--data-root",
            help="Root directory for raw data (default: data/raw)",
        ),
    ] = Path("data/raw"),
    config_path: Annotated[
        Path | None,
        typer.Option("--config", help="Path to variable_harmonization.yaml"),
    ] = None,
    output: Annotated[
        Path | None,
        typer.Option(
            "--output",
            "-o",
            help="Write synthetic frame to Parquet (.parquet) or CSV (.csv)",
        ),
    ] = None,
    dry_run: Annotated[
        bool,
        typer.Option(
            "--dry-run",
            help="Load + harmonize only; do not invoke the synthpop synthesizer",
        ),
    ] = False,
    as_json: Annotated[bool, typer.Option("--json", help="Machine-readable JSON")] = False,
) -> None:
    """Load raw microdata, apply harmonization, optionally synthesize.

    In stub mode (no R / rpy2), this command loads + harmonizes by default
    and only attempts synthesis when --dry-run is omitted. The loader stage
    is enough to verify the end-to-end mapping for module 5 (validation suite)
    development.
    """
    try:
        config = load_harmonization(config_path)
    except HarmonizationError as exc:
        _fail(str(exc))
        return

    source_path = _resolve_nia_path(data_root, source, year, stratum)
    if source_path is None:
        _fail(
            f"No {source} file found under {data_root}/{source}/{year}/ "
            f"for stratum {stratum!r}. Run `uzys download-data --source {source}` first."
        )
        return

    try:
        raw_df = load_nia_digital_divide(source_path)
    except LoadError as exc:
        _fail(str(exc))
        return

    try:
        canonical_df = apply_harmonization(raw_df, source, config)
    except LoadError as exc:
        _fail(f"Harmonization failed for {source}: {exc}")
        return

    if dry_run:
        if as_json:
            payload: dict[str, Any] = {
                "source_id": source,
                "source_year": year,
                "stratum": stratum,
                "path": str(source_path),
                "n_records": canonical_df.height,
                "columns": canonical_df.columns,
                "null_counts": {c: int(canonical_df[c].null_count()) for c in canonical_df.columns},
            }
            typer.echo(json.dumps(payload, ensure_ascii=False, indent=2))
            return

        console = Console()
        console.print(render_population_summary(canonical_df, source_id=source, source_year=year))
        return

    try:
        synthetic_df = synthesize_population(
            canonical_df, method=method, seed=seed
        )
    except SynthesizerNotAvailableError as exc:
        _fail(str(exc))
        return

    if output is not None:
        _write_frame(synthetic_df, output)

    if as_json:
        synth_payload: dict[str, Any] = {
            "source_id": source,
            "method": method,
            "seed": seed,
            "n_input": canonical_df.height,
            "n_synthetic": synthetic_df.height,
            "output_path": str(output) if output is not None else None,
        }
        typer.echo(json.dumps(synth_payload, ensure_ascii=False, indent=2))
        return

    console = Console()
    console.print(
        render_population_summary(
            synthetic_df,
            source_id=f"{source} (synthetic, {method})",
            source_year=year,
        )
    )
    if output is not None:
        console.print(f"\n[green]Wrote[/green] {output}")


def _write_frame(df: pl.DataFrame, path: Path) -> None:

    suffix = path.suffix.lower()
    if suffix == ".parquet":
        df.write_parquet(path)
    elif suffix == ".csv":
        df.write_csv(path)
    else:
        _fail(f"Unsupported output format: {suffix}. Use .parquet or .csv")
        raise typer.Exit(code=1)


def _resolve_nia_path(data_root: Path, source: str, year: int, stratum: str) -> Path | None:
    """Locate the NIA XLSX for a given stratum under the conventional layout."""
    if source != "nia_digital_divide":
        return None

    year_dir = data_root / source / str(year)
    if not year_dir.is_dir():
        return None

    # Convention: 2025_{NN}_{slug}.xlsx — match by slug suffix.
    candidates = sorted(year_dir.glob(f"*_{stratum}.xlsx"))
    if not candidates:
        return None
    return candidates[0]


@app.command()
def validate_population(
    real_frame: Annotated[
        Path | None,
        typer.Option(
            "--real-frame",
            help="Path to real-data CSV/Parquet (defaults to NIA loader output)",
        ),
    ] = None,
    synthetic_frame: Annotated[
        Path | None,
        typer.Option(
            "--synthetic-frame",
            help="Path to synthetic CSV/Parquet (defaults to real-frame for sanity)",
        ),
    ] = None,
    source: Annotated[
        str,
        typer.Option("--source", "-s", help="Source ID for NIA loader default"),
    ] = "nia_digital_divide",
    stratum: Annotated[
        str, typer.Option("--stratum", help="NIA stratum slug")
    ] = "general_public",
    year: Annotated[
        int, typer.Option("--year", help="Data year")
    ] = 2025,
    config_path: Annotated[
        Path | None,
        typer.Option("--config", help="Path to variable_harmonization.yaml"),
    ] = None,
    pmse_perms: Annotated[
        int,
        typer.Option(
            "--pmse-perms",
            help="Number of permutations for S_pMSE null distribution",
        ),
    ] = 100,
    as_json: Annotated[bool, typer.Option("--json", help="Machine-readable JSON")] = False,
) -> None:
    """Run the 10-step validation suite on a real-vs-synthetic frame pair.

    Defaults to self-validation (real-frame vs itself) when --synthetic-frame
    is omitted — useful for sanity-checking the metric implementation. For
    real validation, the caller must supply a synthetic frame produced by
    `uzys build-population` once the R bridge is available.
    """

    if real_frame is not None:
        real_df = _read_frame(real_frame)
    else:
        try:
            harmonization = load_harmonization(config_path)
        except HarmonizationError as exc:
            _fail(str(exc))
            return

        source_path = _resolve_nia_path(Path("data/raw"), source, year, stratum)
        if source_path is None:
            _fail(
                f"No {source} file found for {year}/{stratum}. "
                f"Use --real-frame to pass an explicit CSV/Parquet path."
            )
            return
        try:
            raw = load_nia_digital_divide(source_path)
            real_df = apply_harmonization(raw, source, harmonization)
        except LoadError as exc:
            _fail(str(exc))
            return

    if synthetic_frame is None:
        synthetic_df = real_df.clone()
        synthetic_label = "(self — sanity check)"
    else:
        synthetic_df = _read_frame(synthetic_frame)
        synthetic_label = str(synthetic_frame)

    report = run_validation(real_df, synthetic_df, pmse_perms=pmse_perms)

    if as_json:
        typer.echo(report.model_dump_json(indent=2))
        return

    console = Console()
    console.print(render_validation_report(report))
    console.print(f"\n[dim]Synthetic frame: {synthetic_label}[/dim]")


def _read_frame(path: Path) -> pl.DataFrame:
    """Dispatch CSV/Parquet reader by file extension."""
    import polars as pl

    suffix = path.suffix.lower()
    if suffix in (".csv", ".txt"):
        return pl.read_csv(path)
    if suffix in (".parquet", ".pq"):
        return pl.read_parquet(path)
    _fail(f"Unsupported frame format: {suffix}. Use CSV or Parquet.")
    raise typer.Exit(code=1)


@app.command()
def evaluate_service(
    brief: Annotated[
        Path,
        typer.Option("--brief", "-b", help="Path to service_brief YAML"),
    ],
    population: Annotated[
        Path | None,
        typer.Option(
            "--population",
            "-p",
            help="Path to synthetic population Parquet (defaults to last build output)",
        ),
    ] = None,
    output: Annotated[
        Path | None,
        typer.Option(
            "--output",
            "-o",
            help="Write decision report as JSON",
        ),
    ] = None,
    seed: Annotated[
        int, typer.Option("--seed", help="Simulator seed for reproducibility")
    ] = 42,
    as_json: Annotated[bool, typer.Option("--json", help="Machine-readable JSON")] = False,
) -> None:
    """Run the choice-model decision layer on a synthetic population.

    Loads the service brief + synthetic frame, runs the choice simulator +
    binary logit fit, and reports P(signup), P(paid), WTP per segment.
    Output is always tagged EXPLORATORY (no RP ground truth per A9).
    """
    import polars as pl

    from uzys_synth_consumer.decision.simulator import ChoiceSimulatorConfig

    try:
        service_brief = load_service_brief(brief)
    except BriefError as exc:
        _fail(str(exc))
        return

    pop_path = population or Path("data/synthetic/nia_2025_synth_cart.parquet")
    if not pop_path.exists():
        _fail(
            f"Synthetic population not found: {pop_path}. "
            f"Run `uzys build-population --output {pop_path}` first."
        )
        return

    try:
        pop_df = pl.read_parquet(pop_path) if pop_path.suffix == ".parquet" else pl.read_csv(pop_path)
    except Exception as exc:
        _fail(f"Cannot read population frame {pop_path}: {exc}")
        return

    simulator_config = ChoiceSimulatorConfig(seed=seed)
    report = run_evaluation(pop_df, service_brief, simulator_config=simulator_config)

    if output is not None:
        output.write_text(report.model_dump_json(indent=2), encoding="utf-8")

    if as_json:
        typer.echo(report.model_dump_json(indent=2))
        return

    console = Console()
    console.print(render_decision_report(report))
    if output is not None:
        console.print(f"\n[green]Wrote[/green] {output}")


@app.command()
def robustness_test(
    decision_report: Annotated[
        Path,
        typer.Option(
            "--decision-report",
            "-d",
            help="Path to decision report JSON from `uzys evaluate-service`",
        ),
    ],
    brief: Annotated[
        Path,
        typer.Option("--brief", "-b", help="Path to service_brief YAML"),
    ],
    generator_mode: Annotated[
        str | None,
        typer.Option(
            "--mode",
            "-m",
            help="Generator mode: stub | openai | anthropic (default: auto)",
        ),
    ] = None,
    output: Annotated[
        Path | None,
        typer.Option("--output", "-o", help="Write qualitative report as JSON"),
    ] = None,
    as_json: Annotated[bool, typer.Option("--json", help="Machine-readable JSON")] = False,
) -> None:
    """Run the LLM qualitative layer with 5-layer numeric-leak defense.

    Consumes a decision report (module 6) and generates qualitative
    responses per segment. Every response passes through the regex schema
    validator (layer 1-2), constitutional critic (layer 3), CoVe
    consistency check (layer 4), and population audit (layer 5).
    """
    from uzys_synth_consumer.decision.schema import DecisionReport

    if not decision_report.exists():
        _fail(f"Decision report not found: {decision_report}")
        return

    try:
        decision = DecisionReport.model_validate_json(
            decision_report.read_text(encoding="utf-8")
        )
    except Exception as exc:
        _fail(f"Cannot parse decision report: {exc}")
        return

    try:
        service_brief = load_service_brief(brief)
    except BriefError as exc:
        _fail(str(exc))
        return

    try:
        bundle = run_qualitative_evaluation(
            decision, service_brief=service_brief, generator_mode=generator_mode
        )
    except GeneratorModeError as exc:
        _fail(str(exc))
        return
    except DefenseFailureError as exc:
        _fail(f"5-layer defense failed: {exc}")
        return

    if output is not None:
        output.write_text(bundle.report.model_dump_json(indent=2), encoding="utf-8")

    if as_json:
        typer.echo(bundle.report.model_dump_json(indent=2))
        return

    console = Console()
    console.print(render_qualitative_report(bundle))
    if output is not None:
        console.print(f"\n[green]Wrote[/green] {output}")


@app.command()
def generate_report(
    service_name: Annotated[
        str,
        typer.Option("--name", "-n", help="Service name for the report title"),
    ] = "Service Evaluation",
    validation_report: Annotated[
        Path | None,
        typer.Option("--validation-report", help="Path to validation report JSON (module 5)"),
    ] = None,
    decision_report: Annotated[
        Path | None,
        typer.Option("--decision-report", help="Path to decision report JSON (module 6)"),
    ] = None,
    qualitative_report: Annotated[
        Path | None,
        typer.Option("--qualitative-report", help="Path to qualitative report JSON (module 7)"),
    ] = None,
    output: Annotated[
        Path,
        typer.Option("--output", "-o", help="Output HTML file path"),
    ] = Path("reports/evaluation_report.html"),
    as_json: Annotated[bool, typer.Option("--json", help="Output JSON instead of HTML")] = False,
) -> None:
    """Assemble all upstream artifacts into a standalone HTML report.

    Consumes the JSON outputs of modules 5 (validation), 6 (decision),
    and 7 (llm) and renders a self-contained HTML report with provenance
    tags and the mandatory EXPLORATORY warning banner.
    """
    try:
        report = build_service_report(
            service_name=service_name,
            validation_report_path=validation_report,
            decision_report_path=decision_report,
            qualitative_report_path=qualitative_report,
        )
    except ReportBuildError as exc:
        _fail(str(exc))
        return

    if as_json:
        typer.echo(report.model_dump_json(indent=2))
        return

    try:
        render_html_to_file(report, output)
    except Exception as exc:
        _fail(f"HTML render failed: {exc}")
        return

    console = Console()
    console.print(render_report_preview(report))
    console.print(f"\n[green]Wrote[/green] {output} ({output.stat().st_size:,} bytes)")


@app.command(name="export-survey")
def export_survey(
    output_dir: Annotated[
        Path,
        typer.Option(
            "--output-dir",
            "-o",
            help="Directory for exported CSV + JSON files",
        ),
    ] = Path("survey/"),
    n_tasks: Annotated[
        int,
        typer.Option("--tasks", "-t", help="CBC tasks per respondent"),
    ] = 10,
    n_profiles: Annotated[
        int,
        typer.Option("--profiles", help="Profiles per task (2-4)"),
    ] = 3,
    n_respondents: Annotated[
        int,
        typer.Option("--respondents", help="Planned respondents for design sizing"),
    ] = 300,
    seed: Annotated[
        int,
        typer.Option("--seed", help="Random seed for reproducibility"),
    ] = 42,
    as_json: Annotated[bool, typer.Option("--json", help="Machine-readable summary")] = False,
) -> None:
    """Generate a D-efficient CBC design and export to CSV + JSON for survey fielding.

    Produces platform-ready files importable into Qualtrics, Google Forms,
    or any survey tool. The design is optimized under null prior (beta=0).
    """
    config = CBCDesignConfig(
        n_tasks_per_respondent=n_tasks,
        n_profiles_per_task=n_profiles,
        n_planned_respondents=n_respondents,
        random_seed=seed,
    )
    design = generate_cbc_design(config)

    output_dir.mkdir(parents=True, exist_ok=True)
    csv_path = output_dir / "cbc_design.csv"
    json_path = output_dir / "cbc_design.json"
    write_design_csv(design, csv_path)
    write_design_json(design, json_path)

    if as_json:
        payload: dict[str, Any] = {
            "design_id": design.design_id,
            "d_efficiency": design.d_efficiency,
            "n_tasks": len(design.tasks),
            "n_profiles_per_task": n_profiles,
            "csv_path": str(csv_path),
            "json_path": str(json_path),
        }
        typer.echo(json.dumps(payload, ensure_ascii=False, indent=2))
        return

    console = Console()
    console.print(
        f"[green]Generated[/green] CBC design [cyan]{design.design_id}[/cyan] "
        f"({len(design.tasks)} tasks, D-eff={design.d_efficiency:.4f})"
    )
    console.print(f"  CSV  → {csv_path} ({csv_path.stat().st_size:,} bytes)")
    console.print(f"  JSON → {json_path} ({json_path.stat().st_size:,} bytes)")


@app.command(name="simulate-responses")
def simulate_responses(
    design_path: Annotated[
        Path,
        typer.Argument(help="Path to cbc_design.json from export-survey"),
    ],
    output: Annotated[
        Path,
        typer.Option("--output", "-o", help="Output CSV path for responses"),
    ] = Path("responses.csv"),
    n_respondents: Annotated[
        int,
        typer.Option("--respondents", "-n", help="Number of synthetic respondents"),
    ] = 200,
    seed: Annotated[
        int,
        typer.Option("--seed", help="Random seed for reproducibility"),
    ] = 42,
) -> None:
    """Simulate CBC responses from a design JSON (for testing/demo).

    Generates synthetic choices using an MNL model with realistic Korean
    OTT part-worths. Useful for end-to-end pipeline testing without real
    fielding data.
    """
    if not design_path.exists():
        _fail(f"Design file not found: {design_path}")
        return

    design = CBCDesign.model_validate_json(design_path.read_text(encoding="utf-8"))
    config = CBCResponseSimulatorConfig(seed=seed)
    response_set = simulate_cbc_responses(design, n_respondents=n_respondents, config=config)

    write_responses_csv(response_set, output)

    console = Console()
    console.print(
        f"[green]Simulated[/green] {len(response_set.responses)} choices "
        f"({n_respondents} respondents x {len(design.tasks)} tasks)"
    )
    console.print(f"  → {output} ({output.stat().st_size:,} bytes)")


@app.command(name="analyze-responses")
def analyze_responses(
    design_path: Annotated[
        Path,
        typer.Argument(help="Path to cbc_design.json from export-survey"),
    ],
    responses_path: Annotated[
        Path,
        typer.Argument(help="Path to response CSV (from fielding or simulate-responses)"),
    ],
    as_json: Annotated[bool, typer.Option("--json", help="Machine-readable output")] = False,
) -> None:
    """Analyze CBC responses with conditional logit (McFadden MNL).

    Loads a design JSON and response CSV, fits a conditional logit model,
    and prints part-worth estimates with standard errors.
    """
    if not design_path.exists():
        _fail(f"Design file not found: {design_path}")
        return
    if not responses_path.exists():
        _fail(f"Response file not found: {responses_path}")
        return

    design = CBCDesign.model_validate_json(design_path.read_text(encoding="utf-8"))
    response_set = read_responses_csv(responses_path)

    result = fit_cbc_mnl(design, response_set)

    if as_json:
        wtp = result.compute_wtp()
        payload: dict[str, Any] = {
            "design_id": design.design_id,
            "n_responses": result.n_obs,
            "converged": result.success,
            "log_likelihood": result.log_likelihood,
            "coefficients": dict(
                zip(result.coef_names, result.coef.tolist(), strict=True)
            ),
            "std_errors": result.std_errors.tolist(),
            "wtp_krw": wtp,
        }
        typer.echo(json.dumps(payload, ensure_ascii=False, indent=2))
        return

    from rich.table import Table

    console = Console()
    console.print(
        f"\n[bold cyan]Conditional Logit Results[/bold cyan] "
        f"(design={design.design_id}, n={result.n_obs})"
    )
    console.print(f"  Converged: {'yes' if result.success else 'NO'}")
    console.print(f"  Log-likelihood: {result.log_likelihood:.2f}\n")

    table = Table(title="Part-Worth Estimates", show_lines=False)
    table.add_column("Attribute", style="cyan", no_wrap=True)
    table.add_column("Estimate", justify="right")
    table.add_column("Std. Error", justify="right")
    table.add_column("Sign", justify="center")

    se = result.std_errors
    for i, name in enumerate(result.coef_names):
        est = float(result.coef[i])
        sign = "[green]+[/green]" if est > 0 else "[red]-[/red]"
        table.add_row(name, f"{est:+.4f}", f"{se[i]:.4f}", sign)

    console.print(table)

    wtp = result.compute_wtp()
    wtp_table = Table(title="\nWillingness-to-Pay (KRW vs reference level)", show_lines=False)
    wtp_table.add_column("Attribute", style="cyan", no_wrap=True)
    wtp_table.add_column("WTP (KRW)", justify="right")

    for name, value in wtp.items():
        if value == float("inf"):
            wtp_table.add_row(name, "[red]N/A[/red]")
        else:
            wtp_table.add_row(name, f"{value:+,.0f}")

    console.print(wtp_table)


@app.command(name="market-simulation")
def market_simulation(
    design_path: Annotated[
        Path,
        typer.Argument(help="Path to cbc_design.json"),
    ],
    responses_path: Annotated[
        Path,
        typer.Argument(help="Path to response CSV"),
    ],
    products_path: Annotated[
        Path,
        typer.Argument(help="JSON file defining competing products"),
    ],
    as_json: Annotated[bool, typer.Option("--json", help="Machine-readable output")] = False,
) -> None:
    """Predict market shares for competing products.

    Loads a design JSON, response CSV, and products JSON, fits the
    conditional logit model, then applies the MNL choice rule to predict
    each product's share of the market.

    Products JSON format::

        [
          {"name": "Premium", "monthly_price_krw": 19900,
           "content_library": "comprehensive", "ads": "none",
           "video_quality": "uhd_4k_hdr", "concurrent_streams": "two",
           "offline_download": "yes"},
          ...
        ]
    """
    for path, label in [
        (design_path, "Design"),
        (responses_path, "Response"),
        (products_path, "Products"),
    ]:
        if not path.exists():
            _fail(f"{label} file not found: {path}")
            return

    design = CBCDesign.model_validate_json(design_path.read_text(encoding="utf-8"))
    response_set = read_responses_csv(responses_path)
    result = fit_cbc_mnl(design, response_set)

    products_raw: list[dict[str, Any]] = json.loads(
        products_path.read_text(encoding="utf-8")
    )
    products: list[tuple[str, ServiceProfile]] = []
    for item in products_raw:
        name = item.pop("name")
        profile = ServiceProfile(**item)
        products.append((name, profile))

    shares = simulate_market_share(result, products)

    if as_json:
        typer.echo(json.dumps(shares, ensure_ascii=False, indent=2))
        return

    from rich.table import Table

    console = Console()
    console.print("\n[bold cyan]Market Simulation Results[/bold cyan]\n")

    table = Table(title="Predicted Market Shares", show_lines=False)
    table.add_column("Product", style="cyan", no_wrap=True)
    table.add_column("Share", justify="right")
    table.add_column("Bar", min_width=20)

    for name, share in sorted(shares.items(), key=lambda x: -x[1]):
        bar_len = int(share * 40)
        bar = "[green]" + "=" * bar_len + "[/green]" + " " * (40 - bar_len)
        table.add_row(name, f"{share:.1%}", bar)

    console.print(table)


@app.command(name="optimize-price")
def optimize_price_cmd(
    design_path: Annotated[
        Path,
        typer.Argument(help="Path to cbc_design.json"),
    ],
    responses_path: Annotated[
        Path,
        typer.Argument(help="Path to response CSV"),
    ],
    focal_path: Annotated[
        Path,
        typer.Argument(help="JSON file defining the focal product (price will be swept)"),
    ],
    competitors_path: Annotated[
        Path | None,
        typer.Option("--competitors", "-c", help="JSON file defining competitor products"),
    ] = None,
    market_size: Annotated[
        int,
        typer.Option("--market-size", "-m", help="Total addressable market (customers)"),
    ] = 1_000_000,
    as_json: Annotated[bool, typer.Option("--json", help="Machine-readable output")] = False,
) -> None:
    """Find the revenue-maximizing price for a product.

    Sweeps the focal product across all 6 price levels (5,500 - 29,900 KRW),
    computing market share and expected revenue at each point.
    """
    for path in [design_path, responses_path, focal_path]:
        if not path.exists():
            _fail(f"File not found: {path}")
            return

    design = CBCDesign.model_validate_json(design_path.read_text(encoding="utf-8"))
    response_set = read_responses_csv(responses_path)
    result = fit_cbc_mnl(design, response_set)

    focal_raw: dict[str, Any] = json.loads(focal_path.read_text(encoding="utf-8"))
    focal_raw.pop("name", None)
    focal_product = ServiceProfile(**focal_raw)

    competitors: list[tuple[str, ServiceProfile]] = []
    if competitors_path and competitors_path.exists():
        for item in json.loads(competitors_path.read_text(encoding="utf-8")):
            name = item.pop("name")
            competitors.append((name, ServiceProfile(**item)))

    opt_result = optimize_price(
        result, focal_product, competitors, market_size=market_size
    )

    if as_json:
        payload: dict[str, Any] = {
            "optimal_price_krw": opt_result.optimal_price_krw,
            "optimal_share": opt_result.optimal_share,
            "optimal_revenue": opt_result.optimal_revenue,
            "market_size": opt_result.market_size,
            "ladder": [
                {"price_krw": p.price_krw, "share": p.share, "revenue": p.revenue}
                for p in opt_result.ladder
            ],
        }
        typer.echo(json.dumps(payload, ensure_ascii=False, indent=2))
        return

    from rich.table import Table

    console = Console()
    console.print(
        f"\n[bold green]Optimal Price: {opt_result.optimal_price_krw:,} KRW[/bold green]"
        f"  (share={opt_result.optimal_share:.1%}, "
        f"revenue={opt_result.optimal_revenue:,} KRW)\n"
    )

    table = Table(title="Price Ladder", show_lines=False)
    table.add_column("Price (KRW)", justify="right")
    table.add_column("Share", justify="right")
    table.add_column("Revenue (KRW)", justify="right")
    table.add_column("Bar", min_width=30)

    max_rev = max(p.revenue for p in opt_result.ladder)
    for pp in opt_result.ladder:
        bar_len = int(pp.revenue / max_rev * 30) if max_rev > 0 else 0
        is_optimal = pp.price_krw == opt_result.optimal_price_krw
        prefix = "[bold green]*[/bold green] " if is_optimal else "  "
        bar = prefix + "[cyan]" + "=" * bar_len + "[/cyan]"
        table.add_row(
            f"{pp.price_krw:,}",
            f"{pp.share:.1%}",
            f"{pp.revenue:,}",
            bar,
        )

    console.print(table)


@app.command(name="verify-adoption")
def verify_adoption_cmd(
    population_path: Annotated[
        Path,
        typer.Argument(help="Path to synthetic population CSV (age, gender, income_monthly_krw)"),
    ],
    panel_path: Annotated[
        Path,
        typer.Option("--kisdi-panel", help="KISDI panel media-usage CSV"),
    ] = Path("data/raw/kisdi_media_panel/panel_media_usage.csv"),
    demo_path: Annotated[
        Path,
        typer.Option("--kisdi-demo", help="KISDI demographics CSV"),
    ] = Path("data/raw/kisdi_media_panel/demo_2024.csv"),
    group_by: Annotated[
        str,
        typer.Option("--group-by", help="Group by: age_group or gender"),
    ] = "age_group",
) -> None:
    """Verify synthetic OTT adoption rates against KISDI 2024 real data.

    Calibrates a binary logit from KISDI data, applies it to the synthetic
    population, and compares adoption rates by demographic group.
    PASS = synthetic rates within survey sampling error of real rates.
    """
    import polars as pl

    for path in [population_path, panel_path, demo_path]:
        if not path.exists():
            _fail(f"File not found: {path}")
            return

    console = Console()
    console.print("\n[bold cyan]Step 1: Calibrating from KISDI 2024...[/bold cyan]")
    coeffs = calibrate_from_kisdi(panel_path, demo_path)
    console.print(
        f"  intercept={coeffs.intercept:+.3f}  age={coeffs.age:+.3f}  "
        f"log_income={coeffs.log_income:+.3f}  male={coeffs.male:+.3f}"
    )
    console.print(f"  Pseudo R²={coeffs.pseudo_r_squared:.3f}  N={coeffs.n_observations}")

    console.print("\n[bold cyan]Step 2: Loading synthetic population...[/bold cyan]")
    pop = pl.read_csv(str(population_path))
    console.print(f"  Population: {pop.height:,} persons")

    console.print("\n[bold cyan]Step 3: Verifying adoption rates...[/bold cyan]")
    kisdi_cal = pl.read_csv("data/raw/kisdi_media_panel/calibration_2024.csv")
    result = verify_adoption(pop, coeffs, kisdi_cal, group_column=group_by)

    from rich.table import Table

    verdict_color = "green" if result.passed else "red"
    console.print(
        f"\n[bold {verdict_color}]Verdict: {result.verdict}[/bold {verdict_color}]"
        f"  (MAE={result.overall_mae_pp:.1f}pp, max={result.max_group_error_pp:.1f}pp)"
    )

    table = Table(title=f"\nAdoption Rates by {group_by}", show_lines=False)
    table.add_column("Group", style="cyan")
    table.add_column("Synthetic", justify="right")
    table.add_column("KISDI Real", justify="right")
    table.add_column("Error", justify="right")

    for g in result.groups:
        err_color = "green" if g.error_pp < 3 else "yellow" if g.error_pp < 5 else "red"
        table.add_row(
            g.group,
            f"{g.synthetic_rate:.1%} (n={g.n_synthetic:,})",
            f"{g.real_rate:.1%} (n={g.n_real:,})",
            f"[{err_color}]{g.error_pp:.1f}pp[/{err_color}]",
        )

    console.print(table)


@app.command(name="calibrate")
def calibrate_cmd(
    data_dir: Annotated[
        Path,
        typer.Argument(help="Directory containing KISDI panel CSVs + demo_2024.csv"),
    ],
    year: Annotated[
        str,
        typer.Option("--year", help="Survey year"),
    ] = "2024",
) -> None:
    """Calibrate adoption coefficients for all KISDI service domains.

    Runs binary logit (age + age² + log_income + male → adoption) for
    every domain in DOMAIN_REGISTRY and prints a comparison table.
    """
    console = Console()
    console.print(f"\n[bold cyan]Calibrating from KISDI {year}...[/bold cyan]")

    results = calibrate_all_domains(data_dir, year=year)

    if not results:
        _fail(f"No KISDI data found in {data_dir}")
        return

    from rich.table import Table

    table = Table(title=f"\nCalibrated Coefficients ({len(results)} domains)", show_lines=False)
    table.add_column("Domain", style="cyan")
    table.add_column("N", justify="right")
    table.add_column("Adoption", justify="right")
    table.add_column("Intercept", justify="right")
    table.add_column("Age", justify="right")
    table.add_column("Log Inc", justify="right")
    table.add_column("Male", justify="right")
    table.add_column("R²", justify="right")

    for domain, c in sorted(results.items()):
        table.add_row(
            domain,
            f"{c.n_observations:,}",
            f"{_adoption_rate(c):.1%}",
            f"{c.intercept:+.3f}",
            f"{c.age:+.4f}",
            f"{c.log_income:+.4f}",
            f"{c.male:+.4f}",
            f"{c.pseudo_r_squared:.3f}",
        )

    console.print(table)


def _adoption_rate(c: object) -> float:
    """Rough adoption rate from intercept + average covariates."""
    import math

    z = (
        c.intercept  # type: ignore[attr-defined]
        + c.age * 40  # type: ignore[attr-defined]
        + c.age_squared * 40**2 / 100  # type: ignore[attr-defined]
        + c.log_income * math.log(3_500_000)  # type: ignore[attr-defined]
        + c.male * 0.5  # type: ignore[attr-defined]
    )
    return 1.0 / (1.0 + math.exp(-max(min(z, 500), -500)))


@app.command(name="generic-survey")
def generic_survey_cmd(
    category_yaml: Annotated[
        Path,
        typer.Argument(help="Path to category YAML (e.g. config/cbc_categories/ecommerce.yaml)"),
    ],
    output_dir: Annotated[
        Path,
        typer.Option("--output-dir", "-o", help="Output directory"),
    ] = Path("survey/"),
    n_tasks: Annotated[int, typer.Option("--tasks", "-t")] = 10,
    n_profiles: Annotated[int, typer.Option("--profiles")] = 3,
    seed: Annotated[int, typer.Option("--seed")] = 42,
) -> None:
    """Generate a CBC design for any product category defined in YAML.

    Creates a D-efficient experimental design and exports it as JSON
    for use with the generic analyzer.
    """
    from uzys_synth_consumer.decision.cbc_generic import (
        GenericDesignConfig,
        generate_generic_design,
        load_category_config,
    )

    if not category_yaml.exists():
        _fail(f"Category file not found: {category_yaml}")
        return

    config = load_category_config(category_yaml)
    design = generate_generic_design(
        config,
        GenericDesignConfig(
            n_tasks=n_tasks,
            n_profiles=n_profiles,
            random_seed=seed,
        ),
    )

    output_dir.mkdir(parents=True, exist_ok=True)
    json_path = output_dir / f"{config.category}_design.json"
    json_path.write_text(design.model_dump_json(indent=2), encoding="utf-8")

    console = Console()
    console.print(
        f"[green]Generated[/green] {config.category} design "
        f"({len(design.tasks)} tasks, D-eff={design.d_efficiency:.6f})"
    )
    console.print(f"  → {json_path} ({json_path.stat().st_size:,} bytes)")
    console.print(f"  Params: {config.coef_names()}")


@app.command(name="generic-simulate")
def generic_simulate_cmd(
    category_yaml: Annotated[
        Path,
        typer.Argument(help="Path to category YAML"),
    ],
    design_path: Annotated[Path, typer.Argument(help="Path to generic design JSON")],
    output: Annotated[
        Path,
        typer.Option("--output", "-o", help="Output CSV path"),
    ] = Path("responses.csv"),
    n_respondents: Annotated[int, typer.Option("--respondents", "-n")] = 200,
    betas_path: Annotated[
        Path | None,
        typer.Option("--betas", "-b", help="JSON file with coefficient values"),
    ] = None,
    seed: Annotated[int, typer.Option("--seed")] = 42,
) -> None:
    """Simulate CBC responses for any YAML category.

    If --betas is omitted, auto-generates reasonable defaults:
    price attribute gets -0.0001, all others get alternating ±0.15.

    Betas JSON format::

        {"monthly_fee_krw": -0.0002, "max_resolution_4k": 0.3, ...}
    """
    import numpy as np

    from uzys_synth_consumer.decision.cbc_generic import (
        GenericDesign,
        default_betas,
        load_category_config,
        simulate_generic_responses,
        write_generic_responses_csv,
    )

    for path in [category_yaml, design_path]:
        if not path.exists():
            _fail(f"File not found: {path}")
            return

    config = load_category_config(category_yaml)
    design = GenericDesign.model_validate_json(design_path.read_text(encoding="utf-8"))

    coef_names = config.coef_names()
    if betas_path and betas_path.exists():
        betas_raw: dict[str, Any] = json.loads(betas_path.read_text(encoding="utf-8"))
        betas = np.array([float(betas_raw.get(name, 0.0)) for name in coef_names])
    else:
        betas = default_betas(config)

    responses = simulate_generic_responses(
        design, config, betas, n_respondents=n_respondents, seed=seed
    )
    write_generic_responses_csv(responses, output)

    console = Console()
    console.print(
        f"[green]Simulated[/green] {len(responses)} choices "
        f"({n_respondents} respondents x {len(design.tasks)} tasks)"
    )
    console.print(f"  → {output} ({output.stat().st_size:,} bytes)")


@app.command(name="generic-analyze")
def generic_analyze_cmd(
    category_yaml: Annotated[
        Path,
        typer.Argument(help="Path to category YAML (e.g. config/cbc_categories/ecommerce.yaml)"),
    ],
    design_path: Annotated[
        Path,
        typer.Argument(help="Path to generic design JSON (from generic-survey)"),
    ],
    responses_path: Annotated[
        Path,
        typer.Argument(help="Path to response CSV (respondent_id, task_id, chosen_profile_idx)"),
    ],
    as_json: Annotated[bool, typer.Option("--json", help="Machine-readable output")] = False,
) -> None:
    """Analyze generic CBC responses with conditional logit.

    Loads a YAML category config, design JSON, and response CSV, then fits
    a conditional logit model and prints part-worth estimates with WTP.
    """
    from uzys_synth_consumer.decision.cbc_generic import (
        GenericDesign,
        compute_generic_wtp,
        fit_generic_mnl,
        load_category_config,
        read_generic_responses_csv,
    )

    if not category_yaml.exists():
        _fail(f"Category file not found: {category_yaml}")
        return
    if not design_path.exists():
        _fail(f"Design file not found: {design_path}")
        return
    if not responses_path.exists():
        _fail(f"Response file not found: {responses_path}")
        return

    config = load_category_config(category_yaml)
    design = GenericDesign.model_validate_json(design_path.read_text(encoding="utf-8"))
    responses = read_generic_responses_csv(responses_path)
    result = fit_generic_mnl(design, config, responses)

    if as_json:
        wtp = compute_generic_wtp(result, config)
        payload: dict[str, Any] = {
            "category": config.category,
            "n_responses": result.n_obs,
            "log_likelihood": result.log_likelihood,
            "coefficients": result.coef_dict(),
            "std_errors": result.std_errors.tolist(),
            "wtp": wtp,
        }
        typer.echo(json.dumps(payload, ensure_ascii=False, indent=2))
        return

    from rich.table import Table

    console = Console()
    console.print(
        f"\n[bold cyan]Conditional Logit Results[/bold cyan] "
        f"(category={config.category}, n={result.n_obs})"
    )
    console.print(f"  Log-likelihood: {result.log_likelihood:.2f}\n")

    table = Table(title="Part-Worth Estimates", show_lines=False)
    table.add_column("Attribute", style="cyan", no_wrap=True)
    table.add_column("Estimate", justify="right")
    table.add_column("Std. Error", justify="right")
    table.add_column("Sign", justify="center")

    se = result.std_errors
    for i, name in enumerate(result.coef_names):
        est = float(result.coef[i])
        sign = "[green]+[/green]" if est > 0 else "[red]-[/red]"
        table.add_row(name, f"{est:+.4f}", f"{se[i]:.4f}", sign)

    console.print(table)

    wtp = compute_generic_wtp(result, config)
    if wtp:
        price_attr = config.price_attr
        unit = price_attr.name if price_attr else "?"
        wtp_table = Table(title=f"\nWillingness-to-Pay (vs {unit})", show_lines=False)
        wtp_table.add_column("Attribute", style="cyan", no_wrap=True)
        wtp_table.add_column("WTP", justify="right")

        for name, value in wtp.items():
            if value == float("inf"):
                wtp_table.add_row(name, "[red]N/A[/red]")
            else:
                wtp_table.add_row(name, f"{value:+,.2f}")

        console.print(wtp_table)


@app.command(name="generic-market")
def generic_market_cmd(
    category_yaml: Annotated[
        Path,
        typer.Argument(help="Path to category YAML"),
    ],
    design_path: Annotated[Path, typer.Argument(help="Path to generic design JSON")],
    responses_path: Annotated[Path, typer.Argument(help="Path to response CSV")],
    products_path: Annotated[Path, typer.Argument(help="JSON file defining competing products")],
    as_json: Annotated[bool, typer.Option("--json")] = False,
) -> None:
    """Predict market shares for competing products in any YAML category.

    Products JSON format::

        [
          {"name": "Premium", "monthly_fee_krw": 22000, "max_resolution": "4k", ...},
          {"name": "Basic", "monthly_fee_krw": 0, "max_resolution": "1080p", ...}
        ]
    """
    from uzys_synth_consumer.decision.cbc_generic import (
        GenericDesign,
        GenericProfile,
        fit_generic_mnl,
        load_category_config,
        read_generic_responses_csv,
        simulate_generic_market_share,
    )

    for path, label in [
        (category_yaml, "Category"),
        (design_path, "Design"),
        (responses_path, "Response"),
        (products_path, "Products"),
    ]:
        if not path.exists():
            _fail(f"{label} file not found: {path}")
            return

    config = load_category_config(category_yaml)
    design = GenericDesign.model_validate_json(design_path.read_text(encoding="utf-8"))
    responses = read_generic_responses_csv(responses_path)
    result = fit_generic_mnl(design, config, responses)

    products_raw: list[dict[str, Any]] = json.loads(products_path.read_text(encoding="utf-8"))
    products: list[tuple[str, GenericProfile]] = []
    for item in products_raw:
        name = item.pop("name")
        profile = GenericProfile(**item)
        products.append((name, profile))

    shares = simulate_generic_market_share(result, config, products)

    if as_json:
        typer.echo(json.dumps(shares, ensure_ascii=False, indent=2))
        return

    from rich.table import Table

    console = Console()
    console.print(f"\n[bold cyan]Market Simulation[/bold cyan] (category={config.category})\n")

    table = Table(title="Predicted Market Shares", show_lines=False)
    table.add_column("Product", style="cyan", no_wrap=True)
    table.add_column("Share", justify="right")
    table.add_column("Bar", min_width=20)

    for name, share in sorted(shares.items(), key=lambda x: -x[1]):
        bar_len = int(share * 40)
        bar = "[green]" + "=" * bar_len + "[/green]" + " " * (40 - bar_len)
        table.add_row(name, f"{share:.1%}", bar)

    console.print(table)


@app.command(name="generic-optimize")
def generic_optimize_cmd(
    category_yaml: Annotated[Path, typer.Argument(help="Path to category YAML")],
    design_path: Annotated[Path, typer.Argument(help="Path to generic design JSON")],
    responses_path: Annotated[Path, typer.Argument(help="Path to response CSV")],
    focal_path: Annotated[Path, typer.Argument(help="JSON defining focal product (price swept)")],
    competitors_path: Annotated[
        Path | None,
        typer.Option("--competitors", "-c", help="JSON defining competitor products"),
    ] = None,
    market_size: Annotated[int, typer.Option("--market-size", "-m")] = 1_000_000,
    as_json: Annotated[bool, typer.Option("--json")] = False,
) -> None:
    """Find the revenue-maximizing price for a product in any YAML category.

    Sweeps the focal product across all price levels defined in the YAML,
    computing market share and expected revenue at each point.
    """
    from uzys_synth_consumer.decision.cbc_generic import (
        GenericDesign,
        GenericProfile,
        fit_generic_mnl,
        load_category_config,
        optimize_generic_price,
        read_generic_responses_csv,
    )

    for path in [category_yaml, design_path, responses_path, focal_path]:
        if not path.exists():
            _fail(f"File not found: {path}")
            return

    config = load_category_config(category_yaml)
    design = GenericDesign.model_validate_json(design_path.read_text(encoding="utf-8"))
    responses = read_generic_responses_csv(responses_path)
    result = fit_generic_mnl(design, config, responses)

    focal_raw: dict[str, Any] = json.loads(focal_path.read_text(encoding="utf-8"))
    focal_raw.pop("name", None)
    focal_product = GenericProfile(**focal_raw)

    competitors: list[tuple[str, GenericProfile]] = []
    if competitors_path and competitors_path.exists():
        for item in json.loads(competitors_path.read_text(encoding="utf-8")):
            name = item.pop("name")
            competitors.append((name, GenericProfile(**item)))

    opt = optimize_generic_price(result, config, focal_product, competitors, market_size)

    if as_json:
        payload: dict[str, Any] = {
            "optimal_price": opt.optimal_price,
            "optimal_share": opt.optimal_share,
            "optimal_revenue": opt.optimal_revenue,
            "market_size": opt.market_size,
            "price_unit": opt.price_unit,
            "ladder": [
                {"price": p.price, "share": p.share, "revenue": p.revenue}
                for p in opt.ladder
            ],
        }
        typer.echo(json.dumps(payload, ensure_ascii=False, indent=2))
        return

    from rich.table import Table

    console = Console()
    console.print(
        f"\n[bold green]Optimal Price: {opt.optimal_price:,.0f}[/bold green]"
        f"  ({opt.price_unit})"
        f"  share={opt.optimal_share:.1%}, "
        f"revenue={opt.optimal_revenue:,}\n"
    )

    table = Table(title="Price Ladder", show_lines=False)
    table.add_column(f"Price ({opt.price_unit})", justify="right")
    table.add_column("Share", justify="right")
    table.add_column("Revenue", justify="right")
    table.add_column("Bar", min_width=30)

    max_rev = max(p.revenue for p in opt.ladder) if opt.ladder else 0
    for pp in opt.ladder:
        bar_len = int(pp.revenue / max_rev * 30) if max_rev > 0 else 0
        is_opt = pp.price == opt.optimal_price
        prefix = "[bold green]*[/bold green] " if is_opt else "  "
        bar = prefix + "[cyan]" + "=" * bar_len + "[/cyan]"
        table.add_row(
            f"{pp.price:,.0f}",
            f"{pp.share:.1%}",
            f"{pp.revenue:,}",
            bar,
        )

    console.print(table)


@app.command(name="mxl-estimate")
def mxl_estimate_cmd(
    category_yaml: Annotated[
        Path,
        typer.Argument(help="Path to category YAML (e.g. config/cbc_categories/ecommerce.yaml)"),
    ],
    design_path: Annotated[
        Path,
        typer.Argument(help="Path to generic design JSON (from generic-survey)"),
    ],
    responses_path: Annotated[
        Path,
        typer.Argument(help="Path to response CSV (respondent_id, task_id, chosen_profile_idx)"),
    ],
    random_attrs: Annotated[
        str | None,
        typer.Option("--random", help="Comma-separated attribute names to treat as random (default: all non-price)"),
    ] = None,
    n_draws: Annotated[
        int,
        typer.Option("--draws", help="Number of Monte Carlo draws (min 500 for testing, 2000+ for results)"),
    ] = 2000,
    seed: Annotated[int, typer.Option("--seed", help="Random seed")] = 42,
    as_json: Annotated[bool, typer.Option("--json", help="Machine-readable output")] = False,
) -> None:
    """Estimate a panel Mixed Logit (MXL) model via biogeme.

    MXL relaxes the IIA assumption of conditional logit by allowing
    coefficients to vary randomly across individuals. Requires biogeme 3.3.3+.

    Results are EXPLORATORY_ONLY — derived from synthetic responses, not
    real survey data.
    """
    from uzys_synth_consumer.decision.cbc_generic import (
        GenericDesign,
        load_category_config,
        read_generic_responses_csv,
    )
    from uzys_synth_consumer.decision.mxl_estimator import (
        compute_mxl_wtp,
        fit_generic_mxl,
    )

    if not category_yaml.exists():
        _fail(f"Category file not found: {category_yaml}")
        return
    if not design_path.exists():
        _fail(f"Design file not found: {design_path}")
        return
    if not responses_path.exists():
        _fail(f"Response file not found: {responses_path}")
        return

    config = load_category_config(category_yaml)
    design = GenericDesign.model_validate_json(design_path.read_text(encoding="utf-8"))
    responses = read_generic_responses_csv(responses_path)

    random_list = random_attrs.split(",") if random_attrs else None
    random_list = [r.strip() for r in random_list] if random_list else None

    console = Console()
    console.print(
        f"\n[bold cyan]Estimating MXL[/bold cyan] "
        f"(category={config.category}, draws={n_draws}, "
        f"respondents~{len({r[0] for r in responses})})..."
    )

    result = fit_generic_mxl(
        design,
        config,
        responses,
        random_attributes=random_list,
        n_draws=n_draws,
        seed=seed,
    )

    wtp = compute_mxl_wtp(result, config)

    if as_json:
        payload: dict[str, Any] = {
            "category": config.category,
            "model": "mixed_logit",
            "converged": result.converged,
            "n_draws": result.n_draws,
            "n_individuals": result.n_individuals,
            "n_observations": result.n_obs,
            "log_likelihood": result.log_likelihood,
            "null_log_likelihood": result.null_log_likelihood,
            "mcfadden_r2": result.mcfadden_r2,
            "random_attributes": sorted(result.random_coef_names),
            "coefficients": result.coef_dict(),
            "std_errors": result.std_errors.tolist(),
            "random_stds": result.random_std_dict(),
            "wtp": wtp,
            "exploratory_only": True,
        }
        typer.echo(json.dumps(payload, ensure_ascii=False, indent=2))
        return

    status = "[green]converged[/green]" if result.converged else "[red]NOT converged[/red]"
    r2_str = f"{result.mcfadden_r2:.4f}" if result.mcfadden_r2 is not None else "N/A"
    console.print(f"\n  Status: {status}")
    console.print(f"  Log-likelihood: {result.log_likelihood:.2f}")
    console.print(f"  McFadden R²:    {r2_str}")
    console.print(f"  Draws: {result.n_draws}, Individuals: {result.n_individuals}\n")

    from rich.table import Table

    table = Table(title="MXL Parameter Estimates", show_lines=False)
    table.add_column("Parameter", style="cyan", no_wrap=True)
    table.add_column("Value", justify="right")
    table.add_column("Std. Err", justify="right")
    table.add_column("Type", justify="center")

    for i, name in enumerate(result.all_param_names):
        val = float(result.all_param_values[i])
        se = float(result.all_param_stds[i])
        is_std = name.endswith("_s") and name[2:-2] in result.random_coef_names
        if is_std:
            ptype = "[yellow]sigma (random)[/yellow]"
        elif name.startswith("b_") and name[2:] in result.random_coef_names:
            ptype = "[yellow]mu (random)[/yellow]"
        else:
            ptype = "fixed"
        table.add_row(name, f"{val:+.4f}", f"{se:.4f}", ptype)

    console.print(table)

    if wtp:
        price_attr = config.price_attr
        unit = price_attr.name if price_attr else "?"
        wtp_table = Table(title=f"\nWillingness-to-Pay (mean, vs {unit})", show_lines=False)
        wtp_table.add_column("Attribute", style="cyan", no_wrap=True)
        wtp_table.add_column("WTP", justify="right")
        wtp_table.add_column("Random?", justify="center")

        for name, value in wtp.items():
            rand = "[yellow]yes[/yellow]" if name in result.random_coef_names else "no"
            if value == float("inf"):
                wtp_table.add_row(name, "[red]N/A[/red]", rand)
            else:
                wtp_table.add_row(name, f"{value:+,.2f}", rand)

        console.print(wtp_table)

    console.print(
        "\n[dim]⚠ EXPLORATORY_ONLY — synthetic data, not validated against real survey.[/dim]\n"
    )


@app.command(name="ask")
def ask_cmd(
    prd_path: Annotated[str, typer.Argument(help="PRD YAML file path")],
    questions_path: Annotated[str, typer.Argument(help="Questions YAML file path")],
    respondents: Annotated[int, typer.Option(help="Number of synthetic respondents")] = 500,
    seed: Annotated[int, typer.Option(help="Random seed")] = 42,
    json_output: Annotated[bool, typer.Option("--json", help="JSON output")] = False,
    output: Annotated[str | None, typer.Option("--output", "-o", help="Save report to file (JSON)")] = None,
) -> None:
    """Answer user questions about a service using synthetic consumers.

    Provide a PRD YAML (service description) and a questions YAML (what you
    want to know). The system runs the CBC pipeline once and routes each
    question to the appropriate statistical engine.
    """
    import yaml as yaml_lib

    from uzys_synth_consumer.ask import (
        AskError,
        QuestionItem,
        ServicePRD,
        answer_questions,
    )

    try:
        with open(prd_path, encoding="utf-8") as f:
            prd_data = yaml_lib.safe_load(f)
        if not isinstance(prd_data, dict):
            _fail(f"PRD file '{prd_path}' is empty or not a YAML mapping")
        prd = ServicePRD(**prd_data)

        with open(questions_path, encoding="utf-8") as f:
            q_data = yaml_lib.safe_load(f)
        if not isinstance(q_data, dict):
            _fail(f"Questions file '{questions_path}' is empty or not a YAML mapping")
        questions = [QuestionItem(**q) for q in q_data.get("questions", [])]

        if not questions:
            _fail(f"No questions found in {questions_path}")

        for q in questions:
            if q.type == "feature_compare" and len(q.features) < 2:
                _fail(f"Question '{q.id}' (feature_compare) needs ≥2 features")
            if q.type == "market_share" and not q.products:
                _fail(f"Question '{q.id}' (market_share) needs products list")
            if q.type == "optimal_price" and not q.products:
                _fail(f"Question '{q.id}' (optimal_price) needs competitors to produce meaningful results")

        report = answer_questions(prd, questions, n_respondents=respondents, seed=seed)

        if json_output:
            _console.print_json(report.model_dump_json())

        if output:
            Path(output).write_text(report.model_dump_json(indent=2), encoding="utf-8")
            _console.print(f"  [dim]→ saved to {output}[/dim]")

        if json_output or output:
            return

        _console.print(
            f"\n[bold cyan]Ask Report: {report.service_name}[/bold cyan]"
            f"  ({report.category}, {report.n_respondents} respondents)\n"
        )

        for ans in report.answers:
            provenance_color = "green" if ans.provenance == "VALIDATED" else "yellow"
            _console.print(
                f"[bold]Q: {ans.question_text}[/bold]"
                f"  [{provenance_color}]({ans.provenance})[/{provenance_color}]"
            )
            _console.print(f"  {ans.answer}\n")

        _console.print(
            f"[dim]EXPLORATORY — {report.n_respondents}명 합성소비자 기반. "
            f"실제 설문(n≥300) 전까지 참고용.[/dim]\n"
        )

    except typer.Exit:
        raise
    except AskError as e:
        _fail(str(e))
    except Exception as e:
        _fail(f"ask failed: {e}")


@app.command(name="import-responses")
def import_responses_cmd(
    category_yaml: Annotated[str, typer.Argument(help="Category YAML path")],
    design_path: Annotated[str, typer.Argument(help="Design JSON path")],
    responses_path: Annotated[str, typer.Argument(help="Real CBC responses CSV path")],
    holdout_ratio: Annotated[float, typer.Option(help="Holdout fraction (0-1)")] = 0.2,
    seed: Annotated[int, typer.Option(help="Random seed for split")] = 42,
) -> None:
    """Import real CBC responses, validate via holdout, and compute WTP.

    Splits respondents into train/holdout, fits conditional logit on
    train, and predicts holdout choices. If hit rate exceeds the
    threshold (>1/n_profiles + 5pp), provenance is promoted to VALIDATED.
    """
    import numpy as np
    from rich.table import Table

    from uzys_synth_consumer.decision.cbc_generic import (
        GenericDesign,
        compute_generic_wtp,
        encode_generic_profile,
        fit_generic_mnl,
        load_category_config,
        read_generic_responses_csv,
    )

    try:
        if not (0.0 <= holdout_ratio <= 1.0):
            _fail(f"holdout-ratio must be between 0 and 1, got {holdout_ratio}")
        config = load_category_config(category_yaml)
        design = GenericDesign.model_validate_json(
            Path(design_path).read_text(encoding="utf-8")
        )
        responses = read_generic_responses_csv(responses_path)

        if len(responses) < 100:
            _fail(f"Too few responses ({len(responses)}). Need ≥100 for holdout validation.")

        respondent_ids = sorted({rid for rid, _, _ in responses})
        rng = np.random.default_rng(seed)
        rng.shuffle(respondent_ids)
        n_holdout = max(1, int(len(respondent_ids) * holdout_ratio))
        holdout_ids = set(respondent_ids[:n_holdout])
        train_ids = set(respondent_ids[n_holdout:])

        train_resp = [(r, t, c) for r, t, c in responses if r in train_ids]
        holdout_resp = [(r, t, c) for r, t, c in responses if r in holdout_ids]

        _console.print(
            f"\n[bold cyan]Import-Responses: {config.category}[/bold cyan]"
            f"  ({len(respondent_ids)} respondents → "
            f"{len(train_ids)} train / {len(holdout_ids)} holdout)\n"
        )

        result = fit_generic_mnl(design, config, train_resp)
        wtp = compute_generic_wtp(result, config)

        task_lookup = {t.task_id: t for t in design.tasks}
        n_correct = 0
        n_total = 0
        for _rid, tid, chosen_idx in holdout_resp:
            if tid not in task_lookup:
                continue
            task = task_lookup[tid]
            x_task = np.stack([encode_generic_profile(p, config) for p in task.profiles])
            utilities = x_task @ result.coef
            predicted = int(np.argmax(utilities))
            if predicted == chosen_idx:
                n_correct += 1
            n_total += 1

        hit_rate = n_correct / n_total if n_total > 0 else 0.0
        n_profiles = len(design.tasks[0].profiles) if design.tasks else 3
        random_baseline = 1.0 / n_profiles
        threshold = random_baseline + 0.05

        if hit_rate >= threshold:
            provenance = "VALIDATED"
            verdict = f"PASS (hit rate {hit_rate:.1%} > {threshold:.1%} threshold)"
        else:
            provenance = "EXPLORATORY"
            verdict = f"BELOW THRESHOLD (hit rate {hit_rate:.1%} ≤ {threshold:.1%})"

        _console.print(f"  Holdout validation: {verdict}")
        _console.print(f"  Random baseline: {random_baseline:.1%} ({n_profiles} alternatives)")
        _console.print(f"  Log-likelihood: {result.log_likelihood:.2f}")
        _console.print(f"  N obs (train): {result.n_obs:,}")
        _console.print(f"  Provenance: [{provenance}]")

        _console.print("\n  [bold]Conditional Logit — Recovered Part-Worths[/bold]")
        pw_table = Table(title=f"WTP ({provenance})")
        pw_table.add_column("Attribute", style="cyan")
        pw_table.add_column("Estimate", justify="right")
        pw_table.add_column("Std. Err", justify="right")
        pw_table.add_column("WTP (원)", justify="right")

        for i, name in enumerate(result.coef_names):
            se = result.std_errors[i] if i < len(result.std_errors) else 0.0
            wtp_val = wtp.get(name, 0.0)
            wtp_str = f"{wtp_val:+,.0f}" if abs(wtp_val) < 1e15 else "inf"
            pw_table.add_row(
                name,
                f"{result.coef[i]:+.4f}",
                f"{se:.4f}",
                wtp_str,
            )
        _console.print(pw_table)

        if provenance == "VALIDATED":
            _console.print(
                "\n  [green]✓ VALIDATED — real CBC holdout passed. "
                "WTP values are decision-grade.[/green]\n"
            )
        else:
            _console.print(
                "\n  [yellow]⚠ EXPLORATORY — holdout hit rate below threshold. "
                "Results are directional only.[/yellow]\n"
            )

    except typer.Exit:
        raise
    except Exception as e:
        _fail(f"import-responses failed: {e}")


if __name__ == "__main__":
    app()
