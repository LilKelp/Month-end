# Balance Sheet Recon (Pack Generator)
**Category**: ops
**Version**: v0.1 (updated: 2025-12-17)

## Summary
- Generates the final monthly reconciliation workbook pack for AU/NZ into `03-outputs/balance-sheet-recon/<MonYY>/<AU|NZ>/...`.
- Starts from the clean templates under `02-inputs/templates/balance-sheet-recon/<AU|NZ>/`.
- Replaces the 2nd worksheet using SAP exports under `02-inputs/SAP downloads/<MonYY>/<AU|NZ>/...` (FS10N / ZARAGING / ZAPAGING).

## Parameters
- `--month`: `MonYY` (e.g. `Dec25`).
- `--period`: fiscal period (Mar=1 .. Feb=12).
- `--as-of`: as-of date `YYYY-MM-DD` (used for validation).
- `--countries`: optional comma/space separated list `AU,NZ` (default: both).
- `--overwrite`: overwrite existing output files.
- `--dry-run`: validate inputs and list intended outputs (no writes).
- `--force`: skip month/period validation.
- `--template-root`: override template root folder.
- `--download-root`: override SAP downloads root folder.
- `--output-root`: override tool output root folder.
- `--print-json`: print JSON result to stdout.

## Typical Workflow (Dec25 example)
1. Export SAP reports into `02-inputs/SAP downloads/Dec25/...`:
   - FS10N: run `sap-export-fs10n` for the required GLs per country.
   - ZARAGING: run `sap-export-zaraging` (for 121000).
   - ZAPAGING: run `sap-export-zapaging` (for 211000 & 213800).
2. Generate the final workbook pack:
   - `python 01-system/tools/ops/balance-sheet-recon/balance_sheet_recon.py --month Dec25 --period 10 --as-of 2025-12-31 --overwrite`
3. Open results:
   - `03-outputs/balance-sheet-recon/Dec25/AU/*.xlsx`
   - `03-outputs/balance-sheet-recon/Dec25/NZ/*.xlsx`

## Input / Output Paths
- Templates (inputs): `02-inputs/templates/balance-sheet-recon/<AU|NZ>/*.xlsx`
- SAP raw exports (inputs, gitignored): `02-inputs/SAP downloads/<MonYY>/<AU|NZ>/{FS10N,ZARAGING,ZAPAGING}/...`
- Final workbooks + run logs: `03-outputs/balance-sheet-recon/...`

## Risks / Notes
- If any required SAP export is missing, the tool fails and reports which file is missing.
- SAP `.xls` exports are often UTF-16 tab-delimited text; the tool reads both `.xls` and `.xlsx`.

