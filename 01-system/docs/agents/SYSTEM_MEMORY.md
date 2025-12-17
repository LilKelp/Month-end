# SYSTEM_MEMORY

Canonical Lean Logflow log.

Format:
`YYYY-MM-DD — Title :: change | impact | artifacts`

2025-12-15 — Bootstrap scaffold :: created local-first agent workspace skeleton | ready for Execution Mode runs | AGENTS.md; 01-system/configs/tools/registry.yaml; 03-outputs/README.md; 03-outputs/bootstrap/; 03-outputs/report-writer/
2025-12-15 — Git ignore setup :: added baseline `.gitignore` + keepfiles for scaffold dirs | keeps inputs/outputs and local env out of commits | .gitignore; 02-inputs/README.md; 02-inputs/.gitkeep; 02-inputs/SAP downloads/.gitkeep; 01-system/tools/ops/.gitkeep; 01-system/tools/llms/.gitkeep
2025-12-15 — Ignore API keys file :: gitignored `01-system/configs/apis/API-Keys.md` to prevent accidental commits | secrets stay local | .gitignore
2025-12-15 — Import sap-login tool :: copied `sap_login.py` into this workspace and registered it | enables SAP GUI login step for pipelines | 01-system/tools/ops/sap-login/sap_login.py; 01-system/configs/tools/registry.yaml; 01-system/docs/agents/TOOLS.md; 01-system/docs/user/tools/sap-login.md
2025-12-15 — SAP login smoke test :: ran `sap-login` successfully against SAP GUI | confirms scripting + credentials work on this machine | 03-outputs/sap-login/latest.json; 03-outputs/sap-login/runs/20251215_054012/result.json
2025-12-16 — Balance sheet recon templates :: added AU/NZ template-pack folders under 02-inputs for monthly generation | standardizes inputs for the recon pipeline | 02-inputs/templates/balance-sheet-recon/AU/; 02-inputs/templates/balance-sheet-recon/NZ/
2025-12-16 — Prepaid template period automation :: set `Reconciliation!C2` to auto-calculate from `D2` for prepaid template while preserving notes section | reduces monthly edits for special 141080 file | Nov25(example)/AU/141080 Prepaid Other.xlsx
2025-12-16 — Template pack seeded :: copied Nov25 example workbooks into template pack and cleared `Reconciliation!C7` + `Reconciliation!E7` for manual monthly entry | templates ready for Dec25+ pipeline runs | 02-inputs/templates/balance-sheet-recon/AU/; 02-inputs/templates/balance-sheet-recon/NZ/
2025-12-17 — Ignore SAP downloaded reports :: updated gitignore to ignore files under `02-inputs/SAP downloads/` and clarified inputs guidance | avoids accidental commits/noisy git status | .gitignore; 02-inputs/README.md
2025-12-17 — Cleanup example pack :: removed `Nov25(example)/` from the repo after seeding templates and added local folders for SAP scripting references | keeps repo light while preserving workflow | AGENTS.md; Nov25(example)/; 02-inputs/SAP recordings/
2025-12-17 — FS10N export tool :: added and registered period-aware SAP GUI exporter for cumulative balance line items | enables automated FS10N downloads for reconciliation runs | 01-system/tools/ops/sap-export-fs10n/sap_export_fs10n.py; 01-system/configs/tools/registry.yaml; 01-system/docs/agents/TOOLS.md; 01-system/docs/agents/PLAYBOOKS.md; 01-system/docs/user/tools/sap-export-fs10n.md
2025-12-17 — Aging export tools :: added and registered ZARAGING/ZAPAGING exporters (key-date aware) | enables automated AR/AP aging downloads for reconciliation runs | 01-system/tools/ops/sap-export-zaraging/sap_export_zaraging.py; 01-system/tools/ops/sap-export-zapaging/sap_export_zapaging.py; 01-system/configs/tools/registry.yaml; 01-system/docs/agents/TOOLS.md; 01-system/docs/agents/PLAYBOOKS.md; 01-system/docs/user/tools/sap-export-zaraging.md; 01-system/docs/user/tools/sap-export-zapaging.md
2025-12-17 — Aging exports smoke test :: ran ZARAGING + ZAPAGING for NZ Dec25 as-of 2025-12-31 | confirms key-date exports work end-to-end | 03-outputs/sap-export-zaraging/latest.json; 03-outputs/sap-export-zapaging/latest.json
2025-12-17 — Docs sync :: updated STATE + user index after adding aging export tools | keeps scaffolding up to date for future runs | 01-system/docs/agents/STATE.md; 01-system/docs/user/INDEX.md
