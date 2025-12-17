# PLAYBOOKS

Playbooks map short phrases/aliases to repeatable intents.

## Template
```md
### <phrase / alias>
- **Intent**: <what this does>
- **Inputs**: <what you need from the user>
- **Steps**:
  1. ...
  2. ...
- **Outputs**: `03-outputs/<tool>/...`
- **Tools/Prompts**: <tool names, prompt ids>
```

### export fs10n
- **Intent**: Export FS10N cumulative line items for AU/NZ standard GLs for a given fiscal period/month.
- **Inputs**: Month label `MonYY` (e.g. `Dec25`), fiscal `period` (Mar=1..Feb=12), as-of date (`YYYY-MM-DD`), country (AU/NZ), optional GL override, overwrite yes/no.
- **Steps**:
  1. Ensure SAP GUI is open and logged in (use `sap-login` if needed).
  2. Run `sap-export-fs10n` for the requested month/period/country.
  3. Confirm files exist under `02-inputs/SAP downloads/<MonYY>/<AU|NZ>/FS10N/`.
- **Outputs**: `03-outputs/sap-export-fs10n/...` (run logs) and `02-inputs/SAP downloads/...` (raw exports, gitignored).
- **Tools/Prompts**: `sap-login`, `sap-export-fs10n`

### export zaraging
- **Intent**: Export AR aging (ZARAGING) as-of a key date for AU/NZ.
- **Inputs**: Month label `MonYY` (e.g. `Dec25`), as-of date (`YYYY-MM-DD`), country (AU/NZ), overwrite yes/no.
- **Steps**:
  1. Ensure SAP GUI is open and logged in (use `sap-login` if needed).
  2. Run `sap-export-zaraging`.
  3. Confirm file exists under `02-inputs/SAP downloads/<MonYY>/<AU|NZ>/ZARAGING/`.
- **Outputs**: `03-outputs/sap-export-zaraging/...` (run logs) and `02-inputs/SAP downloads/...` (raw exports, gitignored).
- **Tools/Prompts**: `sap-login`, `sap-export-zaraging`

### export zapaging
- **Intent**: Export AP aging (ZAPAGING) as-of a key date for AU/NZ.
- **Inputs**: Month label `MonYY` (e.g. `Dec25`), as-of date (`YYYY-MM-DD`), country (AU/NZ), overwrite yes/no.
- **Steps**:
  1. Ensure SAP GUI is open and logged in (use `sap-login` if needed).
  2. Run `sap-export-zapaging`.
  3. Confirm file exists under `02-inputs/SAP downloads/<MonYY>/<AU|NZ>/ZAPAGING/`.
- **Outputs**: `03-outputs/sap-export-zapaging/...` (run logs) and `02-inputs/SAP downloads/...` (raw exports, gitignored).
- **Tools/Prompts**: `sap-login`, `sap-export-zapaging`

### generate recon pack
- **Intent**: Generate the final monthly reconciliation workbooks (AU/NZ) from the template pack + SAP exports.
- **Inputs**: Month label `MonYY` (e.g. `Dec25`), fiscal `period` (Mar=1..Feb=12), as-of date (`YYYY-MM-DD`), optional countries (AU/NZ), overwrite yes/no.
- **Steps**:
  1. Export SAP reports into `02-inputs/SAP downloads/<MonYY>/...` using the export playbooks (`export fs10n`, `export zaraging`, `export zapaging`).
  2. Run `balance-sheet-recon` to build the reconciliation pack into `03-outputs/`.
  3. Confirm files exist under `03-outputs/balance-sheet-recon/<MonYY>/<AU|NZ>/`.
- **Outputs**: `03-outputs/balance-sheet-recon/...` (final workbooks + run logs).
- **Tools/Prompts**: `balance-sheet-recon`, `sap-export-fs10n`, `sap-export-zaraging`, `sap-export-zapaging`
