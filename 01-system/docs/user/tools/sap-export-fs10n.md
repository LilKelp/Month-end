# SAP Export FS10N
**Category**: ops
**Version**: v0.1 (updated: 2025-12-17)

## Summary
- Exports FS10N cumulative (`BALANCE_CUM`) line items for a given fiscal period.
- Fiscal calendar assumption: Mar=period 1 .. Feb=period 12; fiscal year ends in Feb.
- Raw SAP export files go to `02-inputs/SAP downloads/...` (gitignored); run logs go to `03-outputs/sap-export-fs10n/...`.

## Parameters
- `--month`: `MonYY` (e.g. `Dec25`).
- `--period`: fiscal period (Mar=1..Feb=12).
- `--as-of`: as-of date `YYYY-MM-DD` (used for validation and fiscal year derivation).
- `--country`: `AU` or `NZ` (defaults company code + GL list).
- `--company-code`: override company code (default AU=8000, NZ=8100).
- `--gl-accounts`: override GL list (comma/space-separated).
- `--fiscal-year`: override fiscal year (default derived from as-of date).
- `--file-ext`: `xls` or `xlsx` (default `xls`).
- `--overwrite`: overwrite existing export files.
- `--download-dir`: override export folder.
- `--row-offset`: ALV row offset applied to period (default 0; recording uses row==period).
- `--connection-index` / `--session-index`: choose SAP GUI connection/session (default 0/0).
- `--dry-run`: validate inputs only (no SAP calls).
- `--force`: skip period validation against as-of date.
- `--print-json`: print JSON result to stdout.

## Example (AU, period 10, Dec25)
- `python 01-system/tools/ops/sap-export-fs10n/sap_export_fs10n.py --month Dec25 --period 10 --as-of 2025-12-31 --country AU --gl-accounts 215020 --overwrite`

## Input / Output paths
- SAP exports: `02-inputs/SAP downloads/<MonYY>/<AU|NZ>/FS10N/...` (gitignored)
- Tool outputs: `03-outputs/sap-export-fs10n/...`

