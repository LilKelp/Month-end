# STATE

**Month/Phase**: 2025-12 — Execution Mode (SAP exports automated)

**Summary**: Templates are seeded and SAP export tools (`sap-login`, `sap-export-fs10n`, `sap-export-zaraging`, `sap-export-zapaging`) are ready; see `01-system/docs/agents/SYSTEM_MEMORY.md` (2025-12-17).

**Next steps**
- Build the month-end reconciliation generator to produce `03-outputs/<MonYY>/{AU,NZ}/...` from templates + SAP exports.
- Confirm full GL lists per country and mapping to template filenames (incl. special `141080` handling).
- Decide how to attach SAP exports into each workbook (Excel COM copy vs parse/import).
