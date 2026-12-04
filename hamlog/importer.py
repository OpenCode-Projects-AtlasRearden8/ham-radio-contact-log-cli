"""CSV import for moving spreadsheet logs into hamlog."""

from __future__ import annotations

import csv
import re
from dataclasses import dataclass
from pathlib import Path

from .models import Contact
from .validation import ValidationError

REQUIRED_COLUMNS = ("callsign", "date", "band", "mode", "rst")

_COLUMN_ALIASES = {
    "call": "callsign",
    "callsign": "callsign",
    "call_sign": "callsign",
    "date": "date",
    "qso_date": "date",
    "band": "band",
    "mode": "mode",
    "rst": "rst",
    "report": "rst",
    "signal_report": "rst",
    "qsl": "qsl",
    "qsl_status": "qsl",
    "rst_sent": "rst_sent",
    "sent_report": "rst_sent",
    "rst_rcvd": "rst_rcvd",
    "received_report": "rst_rcvd",
    "country": "country",
    "dxcc": "country",
    "state": "state",
    "grid": "grid",
    "gridsquare": "grid",
    "grid_square": "grid",
    "notes": "notes",
    "note": "notes",
    "comment": "notes",
    "comments": "notes",
}


class CsvImportError(ValueError):
    """Raised when a CSV file cannot be used as a hamlog import."""

    __slots__ = ()


@dataclass(frozen=True)
class ImportIssue:
    row: int
    message: str


@dataclass(frozen=True)
class ImportResult:
    contacts: list[Contact]
    issues: list[ImportIssue]
    total_rows: int


def _normalize_header(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", (value or "").strip().lower()).strip("_")


def _build_column_map(fieldnames: list[str]) -> dict[str, str]:
    mapping: dict[str, str] = {}
    for header in fieldnames:
        canonical = _COLUMN_ALIASES.get(_normalize_header(header))
        if canonical and canonical not in mapping:
            mapping[canonical] = header
    missing = [name for name in REQUIRED_COLUMNS if name not in mapping]
    if missing:
        raise CsvImportError(
            "missing required column(s): "
            + ", ".join(missing)
            + ". Expected headers such as callsign, date, band, mode, and rst."
        )
    return mapping


def read_csv_contacts(path: str | Path, delimiter: str = ",") -> ImportResult:
    if len(delimiter) != 1:
        raise CsvImportError("the delimiter must be one character")
    file_path = Path(path).expanduser()
    try:
        handle = file_path.open("r", encoding="utf-8-sig", newline="")
    except OSError as exc:
        raise CsvImportError(str(exc)) from exc

    with handle:
        reader = csv.DictReader(handle, delimiter=delimiter)
        if not reader.fieldnames:
            raise CsvImportError("the file is empty or has no header row")
        mapping = _build_column_map(reader.fieldnames)

        contacts: list[Contact] = []
        issues: list[ImportIssue] = []
        total_rows = 0
        try:
            for row_number, row in enumerate(reader, start=2):
                if not any(
                    str(value).strip()
                    for value in row.values()
                    if value is not None
                ):
                    continue
                total_rows += 1
                values = {
                    canonical: (row.get(header) or "").strip()
                    for canonical, header in mapping.items()
                }
                values["qso_date"] = values.pop("date")
                try:
                    contacts.append(Contact.create(**values))
                except ValidationError as exc:
                    issues.append(ImportIssue(row=row_number, message=str(exc)))
        except csv.Error as exc:
            raise CsvImportError(f"could not read CSV: {exc}") from exc

    return ImportResult(contacts=contacts, issues=issues, total_rows=total_rows)
