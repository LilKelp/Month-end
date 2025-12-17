"""
Balance sheet reconciliation pack generator.

Creates monthly AU/NZ Excel workbooks under:
  `03-outputs/balance-sheet-recon/<MonYY>/<AU|NZ>/`

by copying the clean template pack from:
  `02-inputs/templates/balance-sheet-recon/<AU|NZ>/`

and replacing the 2nd worksheet with the matching SAP export from:
- FS10N:    `02-inputs/SAP downloads/<MonYY>/<AU|NZ>/FS10N/<GL> <MONYY> <AU|NZ>.<ext>`
- ZARAGING: `02-inputs/SAP downloads/<MonYY>/<AU|NZ>/ZARAGING/ARAGING <MONYY> <AU|NZ>.<ext>`
- ZAPAGING: `02-inputs/SAP downloads/<MonYY>/<AU|NZ>/ZAPAGING/APAGING <MONYY> <AU|NZ>.<ext>`

SAP "Spreadsheet" exports are often UTF-16 tab-delimited text with a `.xls` extension.
"""

from __future__ import annotations

import argparse
import json
import re
from dataclasses import dataclass
from datetime import date, datetime, timezone
from pathlib import Path

import openpyxl

BASE_DIR = Path(__file__).resolve().parents[4]
DEFAULT_TEMPLATE_ROOT = BASE_DIR / "02-inputs" / "templates" / "balance-sheet-recon"
DEFAULT_DOWNLOAD_ROOT = BASE_DIR / "02-inputs" / "SAP downloads"
DEFAULT_OUTPUT_ROOT = BASE_DIR / "03-outputs" / "balance-sheet-recon"

SUPPORTED_COUNTRIES = {"AU", "NZ"}


@dataclass(frozen=True)
class RunSpec:
    month: str
    period: int
    as_of: date
    countries: tuple[str, ...]
    template_root: Path
    download_root: Path
    output_root: Path
    overwrite: bool
    dry_run: bool
    force: bool


def parse_date(value: str) -> date:
    try:
        return datetime.strptime(value, "%Y-%m-%d").date()
    except ValueError as exc:
        raise ValueError("Invalid --as-of date (expected YYYY-MM-DD): " + value) from exc


def parse_monyy(value: str) -> tuple[int, int]:
    match = re.fullmatch(r"([A-Za-z]{3})(\d{2})", value.strip())
    if not match:
        raise ValueError("Invalid --month (expected MonYY, e.g. Dec25): " + value)
    mon_abbr = match.group(1).lower()
    year_2 = int(match.group(2))
    months = {
        "jan": 1,
        "feb": 2,
        "mar": 3,
        "apr": 4,
        "may": 5,
        "jun": 6,
        "jul": 7,
        "aug": 8,
        "sep": 9,
        "oct": 10,
        "nov": 11,
        "dec": 12,
    }
    month = months.get(mon_abbr)
    if month is None:
        raise ValueError("Invalid --month (unknown month): " + value)
    year = 2000 + year_2
    return month, year


def fiscal_period_from_calendar_month(month: int) -> int:
    # Nova fiscal: Mar=1 .. Feb=12
    if 3 <= month <= 12:
        return month - 2
    return month + 10


def month_start_from_monyy(value: str) -> datetime:
    month, year = parse_monyy(value)
    return datetime(year, month, 1)


def is_formula(value) -> bool:
    return isinstance(value, str) and value.startswith("=")


def normalize_cell_text(value) -> str:
    if value is None:
        return ""
    return str(value).strip()


def read_text_table_from_sap_xls(path: Path) -> list[list[str]]:
    raw = path.read_bytes()
    if raw.startswith(b"\xff\xfe") or raw.startswith(b"\xfe\xff") or b"\x00" in raw[:200]:
        text = raw.decode("utf-16")
    else:
        try:
            text = raw.decode("utf-8-sig")
        except UnicodeDecodeError:
            text = raw.decode("latin-1")

    rows: list[list[str]] = []
    for line in text.splitlines():
        parts = [p.strip() for p in line.split("\t")]
        if all(p == "" for p in parts):
            continue
        rows.append(parts)
    return rows


def read_xlsx_table(path: Path) -> list[list[str]]:
    wb = openpyxl.load_workbook(path, read_only=True, data_only=False)
    ws = wb[wb.sheetnames[0]]
    rows: list[list[str]] = []
    for row in ws.iter_rows(values_only=True):
        cells = [normalize_cell_text(v) for v in row]
        if all(c == "" for c in cells):
            continue
        rows.append(cells)
    wb.close()
    return rows


def find_header_location(
    rows: list[list[str]], expected_header: list[str]
) -> tuple[int, int] | None:
    want = [str(h).strip() for h in expected_header if h is not None and str(h).strip()]
    if not want:
        return None

    want_lower = [w.lower() for w in want]
    match_len = min(len(want_lower), 5)
    want_prefix = want_lower[:match_len]
    for idx, row in enumerate(rows):
        got_lower = [c.strip().lower() for c in row]
        if len(got_lower) < match_len or not got_lower:
            continue
        max_start = len(got_lower) - match_len
        for start in range(0, max_start + 1):
            if got_lower[start : start + match_len] == want_prefix:
                return idx, start
    return None


def trim_trailing_empty_columns(table: list[list[str]]) -> list[list[str]]:
    max_cols = 0
    for row in table:
        last = 0
        for i, c in enumerate(row, start=1):
            if c.strip():
                last = i
        max_cols = max(max_cols, last)
    return [row[:max_cols] for row in table]


def read_export_table(path: Path, expected_header: list[str]) -> list[list[str]]:
    if path.suffix.lower() == ".xlsx":
        rows = read_xlsx_table(path)
    else:
        rows = read_text_table_from_sap_xls(path)

    if not rows:
        return []

    header_loc = find_header_location(rows, expected_header)
    if header_loc is None:
        # Fallback: choose a wide row near the top.
        header_idx = 0
        best = 0
        for idx, row in enumerate(rows[:50]):
            non_empty = sum(1 for c in row if c.strip())
            if non_empty > best:
                best = non_empty
                header_idx = idx
        col_offset = 0
        for i, c in enumerate(rows[header_idx]):
            if c.strip():
                col_offset = i
                break
    else:
        header_idx, col_offset = header_loc

    table = [row[col_offset:] for row in rows[header_idx:]]
    return trim_trailing_empty_columns(table)


def find_download_file(download_dir: Path, base_name: str) -> Path | None:
    for ext in (".xlsx", ".xls"):
        candidate = download_dir / f"{base_name}{ext}"
        if candidate.exists():
            return candidate
    return None


def gl_account_from_filename(filename: str) -> str | None:
    match = re.match(r"^(\d{6})\b", filename)
    return match.group(1) if match else None


def update_reconciliation_sheet(ws, *, period: int, month_start: datetime) -> None:
    ws["D2"].value = month_start
    if not is_formula(ws["C2"].value):
        ws["C2"].value = period
    ws["C7"].value = None
    ws["E7"].value = None


def replace_sheet_values(ws, table: list[list[str]]) -> None:
    if ws.max_row:
        ws.delete_rows(1, ws.max_row)
    for r_idx, row in enumerate(table, start=1):
        for c_idx, value in enumerate(row, start=1):
            ws.cell(row=r_idx, column=c_idx).value = value


def plan_country(spec: RunSpec, country: str) -> dict:
    month_upper = spec.month.upper()

    template_dir = spec.template_root / country
    output_dir = spec.output_root / spec.month / country
    fs10n_dir = spec.download_root / spec.month / country / "FS10N"
    zaraging_dir = spec.download_root / spec.month / country / "ZARAGING"
    zapaging_dir = spec.download_root / spec.month / country / "ZAPAGING"

    templates = sorted(template_dir.glob("*.xlsx")) if template_dir.exists() else []
    jobs: list[dict] = []
    missing: list[dict] = []
    existing_outputs: list[str] = []

    for template_path in templates:
        filename = template_path.name
        gl_account = gl_account_from_filename(filename)
        if gl_account is None:
            missing.append({"template": filename, "reason": "no_gl_prefix"})
            continue

        export_kind: str | None
        export_path: Path | None
        expected_base: str | None

        if gl_account == "121000":
            export_kind = "ZARAGING"
            expected_base = f"ARAGING {month_upper} {country}"
            export_path = find_download_file(zaraging_dir, expected_base)
        elif gl_account == "211000":
            export_kind = "ZAPAGING"
            expected_base = f"APAGING {month_upper} {country}"
            export_path = find_download_file(zapaging_dir, expected_base)
        elif gl_account == "141080":
            export_kind = None
            expected_base = None
            export_path = None
        else:
            export_kind = "FS10N"
            expected_base = f"{gl_account} {month_upper} {country}"
            export_path = find_download_file(fs10n_dir, expected_base)

        if export_kind and export_path is None:
            missing.append(
                {
                    "template": filename,
                    "gl_account": gl_account,
                    "export_kind": export_kind,
                    "expected_file": str(
                        (spec.download_root / spec.month / country / export_kind / f"{expected_base}.xls")
                    )
                    + " or .xlsx",
                }
            )

        out_path = output_dir / filename
        if out_path.exists() and not spec.overwrite:
            existing_outputs.append(str(out_path))

        jobs.append(
            {
                "template": template_path,
                "output": out_path,
                "gl_account": gl_account,
                "export_kind": export_kind,
                "export_path": export_path,
            }
        )

    return {
        "country": country,
        "template_dir": str(template_dir),
        "output_dir": str(output_dir),
        "jobs": jobs,
        "missing_exports": missing,
        "existing_outputs": existing_outputs,
    }


def generate_job(spec: RunSpec, job: dict) -> None:
    month_start = month_start_from_monyy(spec.month)

    template_path: Path = job["template"]
    out_path: Path = job["output"]
    export_path: Path | None = job.get("export_path")

    out_path.parent.mkdir(parents=True, exist_ok=True)

    wb = openpyxl.load_workbook(template_path)
    update_reconciliation_sheet(wb["Reconciliation"], period=spec.period, month_start=month_start)

    if export_path is not None:
        sheet2 = wb[wb.sheetnames[1]]
        header_cells = [sheet2.cell(1, c).value for c in range(1, sheet2.max_column + 1)]
        expected_header: list[str] = []
        for value in header_cells:
            text = normalize_cell_text(value)
            if expected_header and text == "":
                break
            if text:
                expected_header.append(text)

        if expected_header:
            table = read_export_table(export_path, expected_header=expected_header)
            replace_sheet_values(sheet2, table)

    wb.save(out_path)
    wb.close()


def build_runspec(args: argparse.Namespace) -> RunSpec:
    month_str = args.month.strip()
    month_num, year_num = parse_monyy(month_str)

    period = int(args.period)
    if not (1 <= period <= 12):
        raise ValueError("Invalid --period (expected 1..12): " + str(period))

    as_of = parse_date(args.as_of)
    if (as_of.year, as_of.month) != (year_num, month_num) and not args.force:
        raise ValueError(
            f"--month {month_str} does not match --as-of {as_of} (use --force to override)."
        )

    expected_period = fiscal_period_from_calendar_month(month_num)
    if period != expected_period and not args.force:
        raise ValueError(
            f"--period {period} does not match --month {month_str} (expected {expected_period}; use --force to override)."
        )

    countries: list[str] = []
    if args.countries:
        for part in re.split(r"[ ,]+", args.countries.strip()):
            if part:
                countries.append(part.upper())
    else:
        countries = ["AU", "NZ"]

    for c in countries:
        if c not in SUPPORTED_COUNTRIES:
            raise ValueError("Unsupported country in --countries: " + c)

    template_root = Path(args.template_root) if args.template_root else DEFAULT_TEMPLATE_ROOT
    download_root = Path(args.download_root) if args.download_root else DEFAULT_DOWNLOAD_ROOT
    output_root = Path(args.output_root) if args.output_root else DEFAULT_OUTPUT_ROOT

    return RunSpec(
        month=month_str,
        period=period,
        as_of=as_of,
        countries=tuple(countries),
        template_root=template_root,
        download_root=download_root,
        output_root=output_root,
        overwrite=bool(args.overwrite),
        dry_run=bool(args.dry_run),
        force=bool(args.force),
    )


def write_result(output_root: Path, result: dict) -> Path:
    started = datetime.now(timezone.utc)
    run_id = started.strftime("%Y%m%d_%H%M%S")
    run_dir = output_root / "runs" / run_id
    run_dir.mkdir(parents=True, exist_ok=True)
    result_path = run_dir / "result.json"
    result_path.write_text(json.dumps(result, indent=2, sort_keys=True), encoding="utf-8")
    (output_root / "latest.json").write_text(
        json.dumps(result, indent=2, sort_keys=True), encoding="utf-8"
    )
    return result_path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Generate reconciliation workbooks from templates + SAP exports."
    )
    parser.add_argument("--month", required=True, help="MonYY, e.g. Dec25.")
    parser.add_argument("--period", required=True, type=int, help="Fiscal period (Mar=1 .. Feb=12).")
    parser.add_argument("--as-of", required=True, dest="as_of", help="As-of date (YYYY-MM-DD).")
    parser.add_argument("--countries", help="Comma/space separated list (AU,NZ). Default: both.")
    parser.add_argument(
        "--template-root",
        help="Override template root (default: 02-inputs/templates/balance-sheet-recon).",
    )
    parser.add_argument(
        "--download-root",
        help="Override SAP downloads root (default: 02-inputs/SAP downloads).",
    )
    parser.add_argument(
        "--output-root",
        default=str(DEFAULT_OUTPUT_ROOT),
        help="Tool output root (default: 03-outputs/balance-sheet-recon).",
    )
    parser.add_argument("--overwrite", action="store_true", help="Overwrite existing output files.")
    parser.add_argument("--dry-run", action="store_true", help="Validate inputs only; do not write files.")
    parser.add_argument("--force", action="store_true", help="Skip month/period validation.")
    parser.add_argument("--print-json", action="store_true", help="Print machine-readable JSON result.")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    output_root = Path(args.output_root)
    output_root.mkdir(parents=True, exist_ok=True)

    started = datetime.now(timezone.utc)
    result: dict = {
        "ok": False,
        "started_utc": started.isoformat(),
        "tool": "balance-sheet-recon",
    }

    try:
        spec = build_runspec(args)
        result.update(
            {
                "month": spec.month,
                "period": spec.period,
                "as_of": spec.as_of.isoformat(),
                "countries": list(spec.countries),
                "template_root": str(spec.template_root),
                "download_root": str(spec.download_root),
                "output_root": str(spec.output_root),
                "overwrite": spec.overwrite,
                "dry_run": spec.dry_run,
            }
        )

        plans: list[dict] = []
        missing_total: list[dict] = []
        existing_total: list[str] = []

        for country in spec.countries:
            plan = plan_country(spec, country)
            plans.append(plan)
            missing_total.extend([{**m, "country": country} for m in plan.get("missing_exports", [])])
            existing_total.extend(plan.get("existing_outputs", []))

        result["missing_exports"] = missing_total
        result["existing_outputs"] = existing_total

        if existing_total:
            raise FileExistsError(
                "Some outputs already exist (use --overwrite): " + "; ".join(existing_total[:3])
            )
        if missing_total and not spec.dry_run:
            raise FileNotFoundError("Missing required SAP export files for one or more templates.")

        if not spec.dry_run:
            for plan in plans:
                for job in plan["jobs"]:
                    if job.get("export_kind") and job.get("export_path") is None:
                        continue
                    generate_job(spec, job)

        # Summarize generated outputs
        generated: list[str] = []
        for plan in plans:
            for job in plan["jobs"]:
                generated.append(str(job["output"]))
        result["generated"] = generated

        result["ok"] = True
    except Exception as exc:
        result["error"] = f"{type(exc).__name__}: {exc}"

    result_path = write_result(output_root, result)
    if args.print_json:
        print(json.dumps(result, indent=2, sort_keys=True))
    else:
        if result.get("ok"):
            print("[OK] Balance-sheet recon pack ready.")
        else:
            print(f"[ERROR] Recon pack failed: {result.get('error','Unknown error')}")
            if result.get("missing_exports"):
                print("[INFO] Missing exports (sample):")
                for item in result["missing_exports"][:5]:
                    print("  -", item.get("expected_file", item))
        print(f"[INFO] Result: {result_path.relative_to(BASE_DIR)}")

    return 0 if result.get("ok") else 1


if __name__ == "__main__":
    raise SystemExit(main())
