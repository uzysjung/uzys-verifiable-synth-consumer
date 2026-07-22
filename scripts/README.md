# scripts/ — one-off and utility scripts
# 
# Subdirectories:
#   ingestion/   — download scripts for each data source (MDIS, KISDI, KCA, NIA)
#   checksum/    — SHA-256 checksum files for raw data verification
#   harmonize/   — variable harmonization across surveys
#   migration/   — schema/data migrations

# Per A12 methodology:
# - download scripts here are COMMITTED (git-tracked)
# - actual downloaded data is gitignored (data/raw/)
# - contributor runs `uzys download-data` → calls scripts/ingestion/{source}.sh
#   → downloads → writes to data/raw/{source}/{year}/
#   → recomputes SHA-256 → compares to committed checksum in scripts/checksum/
#   → fails loud on mismatch
