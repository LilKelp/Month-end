"""
SAP FS10N export helper (SAP GUI scripting).

Exports cumulative (BALANCE_CUM) line items for a given fiscal period, per GL account.

Conventions in this workspace
- Raw SAP downloads go under `02-inputs/SAP downloads/<MonYY>/<AU|NZ>/FS10N/` (gitignored).
- Tool run logs/results go under `03-outputs/sap-export-fs10n/` (gitignored).

Fiscal year / period (Nova)
- Fiscal year starts in March (period 1) and ends in February (period 12).
- Fiscal year label equals the calendar year in which the fiscal year ends.
  Example: Dec 2025 is period 10 in fiscal year 2026.

This tool assumes SAP GUI is already open and logged in.
"""

from __future__ import annotations

import argparse
import json
import re
import time
from dataclasses import dataclass
from datetime import date, datetime, timezone
from pathlib import Path

import win32com.client

BASE_DIR = Path(__file__).resolve().parents[4]
DEFAULT_DOWNLOAD_ROOT = BASE_DIR / "02-inputs" / "SAP downloads"
DEFAULT_OUTPUT_ROOT = BASE_DIR / "03-outputs" / "sap-export-fs10n"

COUNTRY_TO_COMPANY_CODE: dict[str, str] = {
    "AU": "8000",
    "NZ": "8100",
}

DEFAULT_GL_BY_COUNTRY: dict[str, list[str]] = {
    "AU": ["114480", "215020", "215530", "215600"],
    "NZ": ["114810", "215020", "215530"],
}


@dataclass(frozen=True)
class RunSpec:
    month: str
    period: int
    as_of: date
    country: str
    company_code: str
    fiscal_year: int
    row_index: int
    gl_accounts: list[str]
    download_dir: Path
    overwrite: bool
    file_ext: str


def wait_until(fn, timeout_s: float, sleep_s: float = 0.25):
    deadline = time.time() + timeout_s
    last_exc: Exception | None = None
    while time.time() < deadline:
        try:
            value = fn()
            if value:
                return value
        except Exception as exc:
            last_exc = exc
        time.sleep(sleep_s)
    if last_exc:
        raise last_exc
    return None


def parse_date(value: str) -> date:
    try:
        return datetime.strptime(value, "%Y-%m-%d").date()
    except ValueError as exc:
        raise ValueError("Invalid --as-of date (expected YYYY-MM-DD): " + value) from exc


def parse_monyy(value: str) -> tuple[int, int]:
    """
    Parse strings like 'Dec25' into (month, year).
    """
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


def fiscal_year_for(as_of: date) -> int:
    return as_of.year + 1 if as_of.month >= 3 else as_of.year


def fiscal_period_for(as_of: date) -> int:
    return ((as_of.month - 3) % 12) + 1


def get_scripting_engine() -> object:
    try:
        sapgui = win32com.client.GetObject("SAPGUI")
        return sapgui.GetScriptingEngine
    except Exception:
        ctrl = win32com.client.Dispatch("Sapgui.ScriptingCtrl.1")
        return ctrl.GetScriptingEngine()


def ensure_sap_session(connection_index: int, session_index: int):
    app = get_scripting_engine()
    try:
        connection = app.Children(connection_index)
        session = connection.Children(session_index)
    except Exception as exc:
        raise RuntimeError(
            f"Could not access SAP session (connection {connection_index}, session {session_index})."
        ) from exc
    return session


def get_status_bar_text(session) -> str:
    try:
        sbar = session.findById("wnd[0]/sbar", False)
        if sbar is None:
            return ""
        return str(getattr(sbar, "Text", "")).strip()
    except Exception:
        return ""


def set_okcd(session, code: str) -> None:
    session.findById("wnd[0]/tbar[0]/okcd").text = code
    session.findById("wnd[0]").sendVKey(0)


def press_if_exists(session, element_id: str) -> bool:
    try:
        el = session.findById(element_id, False)
        if el is None:
            return False
        el.press()
        return True
    except Exception:
        return False


def export_current_list_to_spreadsheet(
    session,
    output_path: Path,
    timeout_s: float,
    overwrite: bool,
) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    if output_path.exists():
        if not overwrite:
            raise FileExistsError(f"Output already exists: {output_path}")
        output_path.unlink()

    # List -> Export -> Spreadsheet
    session.findById("wnd[0]/mbar/menu[0]/menu[3]/menu[2]").select()

    # Optional export format picker (recording shows SAPLSPO5 radio list).
    picker = session.findById(
        "wnd[1]/usr/subSUBSCREEN_STEPLOOP:SAPLSPO5:0150/sub:SAPLSPO5:0150/radSPOPLI-SELFLAG[1,0]",
        False,
    )
    if picker is not None:
        picker.select()
        session.findById("wnd[1]/tbar[0]/btn[0]").press()

    # Find the file save dialog window that contains DY_FILENAME (and optionally DY_PATH).
    def _find_save_wnd_index() -> int | None:
        for idx in range(1, 10):
            field = session.findById(f"wnd[{idx}]/usr/ctxtDY_FILENAME", False)
            if field is not None:
                return idx
        return None

    wnd_idx = wait_until(_find_save_wnd_index, timeout_s=timeout_s, sleep_s=0.2)
    if wnd_idx is None:
        raise RuntimeError("Could not find SAP file save dialog (DY_FILENAME).")

    path_field = session.findById(f"wnd[{wnd_idx}]/usr/ctxtDY_PATH", False)
    if path_field is not None:
        path_field.text = str(output_path.parent)

    name_field = session.findById(f"wnd[{wnd_idx}]/usr/ctxtDY_FILENAME")
    name_field.text = output_path.name
    session.findById(f"wnd[{wnd_idx}]/tbar[0]/btn[0]").press()

    # Best-effort: if SAP asks "Replace?", accept (only when overwrite is True and we pre-deleted,
    # this usually shouldn't appear).
    if overwrite:
        press_if_exists(session, "wnd[1]/tbar[0]/btn[0]")

    if not wait_until(lambda: output_path.exists(), timeout_s=timeout_s, sleep_s=0.25):
        raise RuntimeError(f"SAP export did not create expected file: {output_path}")


def run_fs10n_export(session, spec: RunSpec, timeout_s: float) -> list[dict]:
    exported: list[dict] = []

    for gl_account in spec.gl_accounts:
        set_okcd(session, "/nFS10N")

        session.findById("wnd[0]/usr/ctxtRACCT-LOW").text = gl_account
        session.findById("wnd[0]/usr/ctxtRBUKRS-LOW").text = spec.company_code
        session.findById("wnd[0]/usr/txtRYEAR").text = str(spec.fiscal_year)
        session.findById("wnd[0]/tbar[1]/btn[8]").press()

        def _get_grid():
            return session.findById(
                "wnd[0]/usr/cntlFDBL_BALANCE_CONTAINER/shellcont/shell",
                False,
            )

        grid = wait_until(_get_grid, timeout_s=timeout_s, sleep_s=0.25)
        if grid is None:
            raise RuntimeError("FS10N balance grid did not appear.")

        grid.setCurrentCell(spec.row_index, "BALANCE_CUM")
        grid.selectedRows = str(spec.row_index)
        grid.doubleClickCurrentCell()

        filename = f"{gl_account} {spec.month.upper()} {spec.country}.{spec.file_ext}"
        output_path = spec.download_dir / filename
        export_current_list_to_spreadsheet(
            session=session,
            output_path=output_path,
            timeout_s=timeout_s,
            overwrite=spec.overwrite,
        )

        exported.append(
            {
                "gl_account": gl_account,
                "file": str(output_path),
                "ok": True,
            }
        )

    return exported


def build_runspec(args: argparse.Namespace) -> RunSpec:
    month_str = args.month.strip()
    month_num, year_num = parse_monyy(month_str)

    as_of = parse_date(args.as_of)
    if (as_of.year, as_of.month) != (year_num, month_num):
        raise ValueError(
            f"--month {month_str} does not match --as-of {as_of} (expected {year_num:04d}-{month_num:02d}-..)."
        )

    period_expected = fiscal_period_for(as_of)
    if args.period != period_expected and not args.force:
        raise ValueError(
            f"--period {args.period} does not match expected fiscal period {period_expected} for --as-of {as_of} "
            "(use --force to override)."
        )

    country = args.country.strip().upper()
    if country not in COUNTRY_TO_COMPANY_CODE:
        raise ValueError("Unsupported --country: " + country)

    company_code = args.company_code.strip() if args.company_code else COUNTRY_TO_COMPANY_CODE[country]
    fiscal_year = args.fiscal_year if args.fiscal_year is not None else fiscal_year_for(as_of)

    row_index = args.period + int(args.row_offset)
    if row_index < 0:
        raise ValueError("Computed ALV row index is negative; check --row-offset.")

    if args.gl_accounts:
        gl_accounts = [s.strip() for s in re.split(r"[,\s]+", args.gl_accounts) if s.strip()]
    else:
        gl_accounts = DEFAULT_GL_BY_COUNTRY[country]

    file_ext = args.file_ext.lower().lstrip(".")
    if file_ext not in {"xls", "xlsx"}:
        raise ValueError("Unsupported --file-ext (expected xls or xlsx): " + args.file_ext)

    download_dir = (
        Path(args.download_dir)
        if args.download_dir
        else (DEFAULT_DOWNLOAD_ROOT / month_str / country / "FS10N")
    )

    return RunSpec(
        month=month_str,
        period=args.period,
        as_of=as_of,
        country=country,
        company_code=company_code,
        fiscal_year=fiscal_year,
        row_index=row_index,
        gl_accounts=gl_accounts,
        download_dir=download_dir,
        overwrite=args.overwrite,
        file_ext=file_ext,
    )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Export FS10N cumulative line items via SAP GUI scripting.")
    parser.add_argument("--month", required=True, help="MonYY, e.g. Dec25.")
    parser.add_argument("--period", required=True, type=int, help="Fiscal period number (Mar=1 .. Feb=12).")
    parser.add_argument("--as-of", required=True, dest="as_of", help="As-of date (YYYY-MM-DD).")
    parser.add_argument("--country", required=True, help="AU or NZ.")
    parser.add_argument("--company-code", help="Override company code (default derived from country).")
    parser.add_argument(
        "--gl-accounts",
        help="Comma/space separated GL list. Default is per-country standard list.",
    )
    parser.add_argument("--fiscal-year", type=int, help="Override fiscal year (default derived from as-of date).")
    parser.add_argument(
        "--download-dir",
        help="Output folder for SAP export files (default: 02-inputs/SAP downloads/<MonYY>/<country>/FS10N).",
    )
    parser.add_argument(
        "--file-ext",
        default="xls",
        help="Export file extension (xls or xlsx). Default: xls.",
    )
    parser.add_argument("--overwrite", action="store_true", help="Overwrite existing export files if present.")
    parser.add_argument(
        "--row-offset",
        type=int,
        default=0,
        help="ALV grid row offset applied to period (default 0; recording uses row==period).",
    )
    parser.add_argument("--connection-index", type=int, default=0)
    parser.add_argument("--session-index", type=int, default=0)
    parser.add_argument("--timeout-s", type=float, default=180.0)
    parser.add_argument("--dry-run", action="store_true", help="Validate inputs and print plan; do not call SAP.")
    parser.add_argument("--force", action="store_true", help="Skip period validation against as-of date.")
    parser.add_argument("--output-root", default=str(DEFAULT_OUTPUT_ROOT))
    parser.add_argument("--print-json", action="store_true", help="Print machine-readable JSON result to stdout.")
    return parser.parse_args()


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


def main() -> int:
    args = parse_args()
    output_root = Path(args.output_root)
    output_root.mkdir(parents=True, exist_ok=True)

    started = datetime.now(timezone.utc)
    result: dict = {
        "ok": False,
        "started_utc": started.isoformat(),
        "tool": "sap-export-fs10n",
    }

    try:
        spec = build_runspec(args)
        result.update(
            {
                "month": spec.month,
                "period": spec.period,
                "as_of": spec.as_of.isoformat(),
                "country": spec.country,
                "company_code": spec.company_code,
                "fiscal_year": spec.fiscal_year,
                "row_index": spec.row_index,
                "gl_accounts": spec.gl_accounts,
                "download_dir": str(spec.download_dir),
                "overwrite": spec.overwrite,
                "file_ext": spec.file_ext,
            }
        )

        if args.dry_run:
            result["mode"] = "dry_run"
            result["ok"] = True
        else:
            session = ensure_sap_session(args.connection_index, args.session_index)
            exported = run_fs10n_export(session=session, spec=spec, timeout_s=args.timeout_s)
            result["exported"] = exported
            result["ok"] = True
    except Exception as exc:
        result["error"] = f"{type(exc).__name__}: {exc}"
        status = ""
        try:
            session = ensure_sap_session(args.connection_index, args.session_index)
            status = get_status_bar_text(session)
        except Exception:
            status = ""
        if status:
            result["sap_status"] = status

    result_path = write_result(output_root, result)
    if args.print_json:
        print(json.dumps(result, indent=2, sort_keys=True))
    else:
        if result.get("ok"):
            count = len(result.get("exported", [])) if not args.dry_run else 0
            print(f"[OK] FS10N export ready ({count} files).")
        else:
            print(f"[ERROR] FS10N export failed: {result.get('error','Unknown error')}")
        print(f"[INFO] Result: {result_path.relative_to(BASE_DIR)}")
    return 0 if result.get("ok") else 1


if __name__ == "__main__":
    raise SystemExit(main())

