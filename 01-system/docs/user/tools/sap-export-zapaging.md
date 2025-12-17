# SAP Export ZAPAGING
**Category**: ops
**Version**: v0.1 (updated: 2025-12-17)

## Summary
- Exports AP aging from `ZAPAGING` as-of a key date (includes both recon accounts as configured in the transaction).
- Converts `--as-of` (`YYYY-MM-DD`) to SAP `DDMMYY` key date (e.g., `2025-12-31` → `311225`).
- Raw SAP export files go to `02-inputs/SAP downloads/...` (gitignored); run logs go to `03-outputs/sap-export-zapaging/...`.

## Parameters
- `--month`: `MonYY` (e.g. `Dec25`).
- `--as-of`: as-of date `YYYY-MM-DD`.
- `--country`: `AU` or `NZ` (defaults company code).
- `--company-code`: override company code (default AU=8000, NZ=8100).
- `--file-ext`: `xls` or `xlsx` (default `xls`).
- `--overwrite`: overwrite existing export file.
- `--download-dir`: override export folder.
- `--connection-index` / `--session-index`: choose SAP GUI connection/session (default 0/0).
- `--dry-run`: validate inputs only (no SAP calls).
- `--force`: skip month validation against as-of date.
- `--print-json`: print JSON result to stdout.

## Example (NZ, Dec25)
- `python 01-system/tools/ops/sap-export-zapaging/sap_export_zapaging.py --month Dec25 --as-of 2025-12-31 --country NZ --overwrite`

## Input / Output paths
- SAP exports: `02-inputs/SAP downloads/<MonYY>/<AU|NZ>/ZAPAGING/...` (gitignored)
- Tool outputs: `03-outputs/sap-export-zapaging/...`

