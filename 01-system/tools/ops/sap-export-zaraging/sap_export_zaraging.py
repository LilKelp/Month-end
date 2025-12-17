"""
SAP ZARAGING export helper (SAP GUI scripting).

Exports AR aging as-of a key date.

Conventions in this workspace
- Raw SAP downloads go under `02-inputs/SAP downloads/<MonYY>/<AU|NZ>/ZARAGING/` (gitignored).
- Tool run logs/results go under `03-outputs/sap-export-zaraging/` (gitignored).

Date handling
- The SAP selection field uses DDMMYY format (e.g., 311225 for 2025-12-31).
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
DEFAULT_OUTPUT_ROOT = BASE_DIR / "03-outputs" / "sap-export-zaraging"

COUNTRY_TO_COMPANY_CODE: dict[str, str] = {
    "AU": "8000",
    "NZ": "8100",
}


@dataclass(frozen=True)
class RunSpec:
    month: str
    as_of: date
    key_date_ddmmyy: str
    country: str
    company_code: str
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


def export_list_to_spreadsheet(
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

    # In the recording: menu[0]/menu[1]/menu[2] for ZARAGING
    session.findById("wnd[0]/mbar/menu[0]/menu[1]/menu[2]").select()

    # Optional export format picker (SAPLSPO5 radio list).
    picker = session.findById(
        "wnd[1]/usr/subSUBSCREEN_STEPLOOP:SAPLSPO5:0150/sub:SAPLSPO5:0150/radSPOPLI-SELFLAG[1,0]",
        False,
    )
    if picker is not None:
        picker.select()
        session.findById("wnd[1]/tbar[0]/btn[0]").press()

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

    if not wait_until(lambda: output_path.exists(), timeout_s=timeout_s, sleep_s=0.25):
        raise RuntimeError(f"SAP export did not create expected file: {output_path}")


def run_export(session, spec: RunSpec, timeout_s: float) -> dict:
    set_okcd(session, "/nZARAGING")

    session.findById("wnd[0]/usr/ctxtP_ZFBDT").text = spec.key_date_ddmmyy
    session.findById("wnd[0]/usr/ctxtS_BUKRS-LOW").text = spec.company_code
    session.findById("wnd[0]/tbar[1]/btn[8]").press()

    filename = f"ARAGING {spec.month.upper()} {spec.country}.{spec.file_ext}"
    output_path = spec.download_dir / filename
    export_list_to_spreadsheet(
        session=session,
        output_path=output_path,
        timeout_s=timeout_s,
        overwrite=spec.overwrite,
    )

    return {"file": str(output_path), "ok": True}


def build_runspec(args: argparse.Namespace) -> RunSpec:
    month_str = args.month.strip()
    month_num, year_num = parse_monyy(month_str)
    as_of = parse_date(args.as_of)
    if (as_of.year, as_of.month) != (year_num, month_num) and not args.force:
        raise ValueError(
            f"--month {month_str} does not match --as-of {as_of} (use --force to override)."
        )

    country = args.country.strip().upper()
    if country not in COUNTRY_TO_COMPANY_CODE:
        raise ValueError("Unsupported --country: " + country)

    company_code = args.company_code.strip() if args.company_code else COUNTRY_TO_COMPANY_CODE[country]
    key_date_ddmmyy = as_of.strftime("%d%m%y")

    file_ext = args.file_ext.lower().lstrip(".")
    if file_ext not in {"xls", "xlsx"}:
        raise ValueError("Unsupported --file-ext (expected xls or xlsx): " + args.file_ext)

    download_dir = (
        Path(args.download_dir)
        if args.download_dir
        else (DEFAULT_DOWNLOAD_ROOT / month_str / country / "ZARAGING")
    )

    return RunSpec(
        month=month_str,
        as_of=as_of,
        key_date_ddmmyy=key_date_ddmmyy,
        country=country,
        company_code=company_code,
        download_dir=download_dir,
        overwrite=args.overwrite,
        file_ext=file_ext,
    )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Export ZARAGING via SAP GUI scripting.")
    parser.add_argument("--month", required=True, help="MonYY, e.g. Dec25.")
    parser.add_argument("--as-of", required=True, dest="as_of", help="As-of date (YYYY-MM-DD).")
    parser.add_argument("--country", required=True, help="AU or NZ.")
    parser.add_argument("--company-code", help="Override company code (default derived from country).")
    parser.add_argument(
        "--download-dir",
        help="Output folder for SAP export files (default: 02-inputs/SAP downloads/<MonYY>/<country>/ZARAGING).",
    )
    parser.add_argument(
        "--file-ext",
        default="xls",
        help="Export file extension (xls or xlsx). Default: xls.",
    )
    parser.add_argument("--overwrite", action="store_true", help="Overwrite existing export file if present.")
    parser.add_argument("--connection-index", type=int, default=0)
    parser.add_argument("--session-index", type=int, default=0)
    parser.add_argument("--timeout-s", type=float, default=240.0)
    parser.add_argument("--dry-run", action="store_true", help="Validate inputs and print plan; do not call SAP.")
    parser.add_argument("--force", action="store_true", help="Skip month validation against as-of date.")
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
        "tool": "sap-export-zaraging",
    }

    try:
        spec = build_runspec(args)
        result.update(
            {
                "month": spec.month,
                "as_of": spec.as_of.isoformat(),
                "key_date_ddmmyy": spec.key_date_ddmmyy,
                "country": spec.country,
                "company_code": spec.company_code,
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
            exported = run_export(session=session, spec=spec, timeout_s=args.timeout_s)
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
            print("[OK] ZARAGING export ready (1 file).")
        else:
            print(f"[ERROR] ZARAGING export failed: {result.get('error','Unknown error')}")
        print(f"[INFO] Result: {result_path.relative_to(BASE_DIR)}")
    return 0 if result.get("ok") else 1


if __name__ == "__main__":
    raise SystemExit(main())

