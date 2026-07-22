# tests/ — pytest test suites
#
# Per A12 (Reproducibility Stack):
# - unit/         — function-level tests
# - integration/  — end-to-end pipeline tests (require real/sampled data)
# - statistical/  — TVD, KS, pMSE, design effect, stability battery

# Markers (pyproject.toml [tool.pytest.ini_options]):
#   @pytest.mark.statistical  — verifies statistical properties
#   @pytest.mark.integration  — requires real data ingestion
#   @pytest.mark.slow         — >10s (multi-seed, MXL fit)
