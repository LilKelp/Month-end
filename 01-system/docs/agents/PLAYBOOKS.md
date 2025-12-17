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

