# Checksum records

SHA-256 checksums for raw microdata files are stored here AFTER the user
manually downloads files via `scripts/ingestion/{source}.sh`. We do not
commit checksums for files that do not exist locally — the absence of a
checksum file (or a comment-only placeholder) means "no data verified yet".

## File format

Standard `sha256sum` format, one record per line:

```
<64-hex-lowercase-sha256>  <relative-path-from-data/raw/{source}/>
```

Two spaces separate the digest from the filename. Lines starting with `#`
are comments and ignored by `uzys download-data --verify`.

## Example

After downloading `data/raw/kisdi_media_panel/2025/household_2025.csv` and
computing its digest:

```sh
cd data/raw/kisdi_media_panel
shasum -a 256 2025/household_2025.csv
# outputs: 3a7bd...e4  2025/household_2025.csv
```

Append that line to `scripts/checksum/kisdi.sha256` (creating it if missing)
and commit only the checksum file. The raw data stays gitignored.

## Governance

Per A10 (PIPA) and `config/data_sources.yaml::common`:

- Raw microdata: **never** in git (gitignored under `data/raw/`)
- Checksum records: **always** in git (here, this directory)
- The `uzys download-data --verify-only` command exits non-zero if any
  file's actual SHA-256 disagrees with the record here.
