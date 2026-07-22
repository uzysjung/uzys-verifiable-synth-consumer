# Placeholder — CLI entry point.
# Implementation in Phase C: `uzys` command with subcommands per pyproject.toml [tool.poe.tasks].
import typer

app = typer.Typer(
    name="uzys",
    help="Verifiable synthetic Korean consumer agent framework",
    no_args_is_help=True,
    add_completion=False,
)


@app.command()
def research_sources() -> None:
    """Survey MDIS/KISDI/KCA/NIA catalog and refresh metadata."""
    raise NotImplementedError("Phase C implementation pending")


@app.command()
def download_data() -> None:
    """Download via scripts/ingestion/, verify checksum."""
    raise NotImplementedError("Phase C implementation pending")


@app.command()
def validate_raw_data() -> None:
    """Schema + checksum + sample-size validation."""
    raise NotImplementedError("Phase C implementation pending")


@app.command()
def build_population() -> None:
    """Synthetic population via synthpop/simPop weighted synthesis."""
    raise NotImplementedError("Phase C implementation pending")


@app.command()
def validate_population() -> None:
    """10-step validation suite (TVD, KS, pMSE, n_eff, stability)."""
    raise NotImplementedError("Phase C implementation pending")


@app.command()
def evaluate_service(
    service_brief: str = typer.Option(..., "--brief", "-b", help="Path to service_brief YAML"),
) -> None:
    """Choice model + qualitative LLM evaluation."""
    raise NotImplementedError("Phase C implementation pending")


@app.command()
def robustness_test() -> None:
    """5-seed x 2-model x 3-prompt stability battery."""
    raise NotImplementedError("Phase C implementation pending")


@app.command()
def generate_report() -> None:
    """HTML/PDF report generation."""
    raise NotImplementedError("Phase C implementation pending")


if __name__ == "__main__":
    app()
