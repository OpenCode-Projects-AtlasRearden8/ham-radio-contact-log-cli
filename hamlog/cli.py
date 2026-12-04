"""Command-line interface for the hamlog contact log."""

from __future__ import annotations

import argparse
import os
import sqlite3
import sys
from pathlib import Path

from . import __version__
from .adif import export_adif
from .awards import DXCC_TARGET, WAS_TARGET, summarize
from .importer import CsvImportError, read_csv_contacts
from .markdown import render_markdown
from .models import Contact
from .notes import NoteDraftError, build_prompt, draft_note
from .storage import Database
from .validation import ValidationError


def _positive_int(value: str) -> int:
    try:
        number = int(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("must be a whole number") from exc
    if number < 1:
        raise argparse.ArgumentTypeError("must be at least 1")
    return number


def _positive_float(value: str) -> float:
    try:
        number = float(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("must be a number") from exc
    if number <= 0:
        raise argparse.ArgumentTypeError("must be greater than 0")
    return number


def _default_db() -> str:
    return os.environ.get("HAMLOG_DB", "~/.hamlog/hamlog.db")


def _delimiter(value: str) -> str:
    aliases = {"comma": ",", "semicolon": ";", "pipe": "|", "tab": "\t"}
    resolved = aliases.get(value.lower(), value)
    if len(resolved) != 1:
        raise argparse.ArgumentTypeError("must be one character or one of: comma, semicolon, pipe, tab")
    return resolved


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="hamlog",
        description=(
            "A friendly local-first ham radio contact log. "
            "Log contacts, track QSL status, export ADIF and Markdown, and see award progress."
        ),
        epilog=(
            "Example: hamlog --db contacts.db add --callsign K1ABC --date 2026-12-01 "
            "--band 20m --mode SSB --rst 59"
        ),
    )
    parser.add_argument(
        "--db",
        default=_default_db(),
        help="SQLite log file (default: $HAMLOG_DB or ~/.hamlog/hamlog.db)",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")

    subparsers = parser.add_subparsers(dest="command", metavar="command")

    add = subparsers.add_parser("add", help="log a new contact")
    add.add_argument("--callsign", required=True, help="contact callsign, such as K1ABC or W1AW/P")
    add.add_argument(
        "--date",
        required=True,
        help="contact date: YYYY-MM-DD, YYYYMMDD, or MM/DD/YYYY",
    )
    add.add_argument("--band", required=True, help="band, such as 20m, 40m, 2m, or 70cm")
    add.add_argument("--mode", required=True, help="mode, such as SSB, CW, FM, FT8, or FT4")
    add.add_argument("--rst", required=True, help="signal report, such as 59, 599, or -12")
    add.add_argument("--qsl", default="none", help="QSL status: none, requested, sent, received, confirmed")
    add.add_argument("--rst-sent", default=None, help="signal report you sent, if different from --rst")
    add.add_argument("--rst-rcvd", default=None, help="signal report you received, if different from --rst")
    add.add_argument("--country", default="", help="country or DXCC entity, such as United States")
    add.add_argument("--state", default="", help="US state code or full name, such as IN or Indiana")
    add.add_argument("--grid", default="", help="Maidenhead grid square, such as EM69 or EM69ab")
    add.add_argument("--notes", default="", help="short notes about the contact")
    add.set_defaults(func=cmd_add)

    import_csv = subparsers.add_parser(
        "import-csv",
        help="import contacts from a CSV spreadsheet",
    )
    import_csv.add_argument("file", help="CSV file with a header row")
    import_csv.add_argument(
        "--delimiter",
        type=_delimiter,
        default=",",
        help="field delimiter: a character, comma, semicolon, pipe, or tab (default: comma)",
    )
    import_csv.add_argument(
        "--dry-run",
        action="store_true",
        help="validate the rows without saving anything",
    )
    import_csv.set_defaults(func=cmd_import_csv)

    listing = subparsers.add_parser("list", help="list logged contacts")
    listing.add_argument("--band", default=None, help="only show this band")
    listing.add_argument("--mode", default=None, help="only show this mode")
    listing.add_argument("--qsl", default=None, help="only show this QSL status")
    listing.add_argument("--callsign", default=None, help="only show callsigns containing this text")
    listing.add_argument("--limit", type=_positive_int, default=None, help="maximum rows to show")
    listing.set_defaults(func=cmd_list)

    show = subparsers.add_parser("show", help="show one contact in full")
    show.add_argument("id", type=int, help="contact ID")
    show.set_defaults(func=cmd_show)

    qsl = subparsers.add_parser("qsl", help="update a contact's QSL status")
    qsl.add_argument("id", type=int, help="contact ID")
    qsl.add_argument("--status", required=True, help="none, requested, sent, received, or confirmed")
    qsl.set_defaults(func=cmd_qsl)

    export = subparsers.add_parser("export", help="export contacts as ADIF or Markdown")
    export.add_argument("format", choices=("adif", "markdown"), help="export format")
    export.add_argument("-o", "--output", default=None, help="write to this file instead of stdout")
    export.set_defaults(func=cmd_export)

    awards = subparsers.add_parser("awards", help="summarize DXCC, WAS, and VUCC progress")
    awards.set_defaults(func=cmd_awards)

    note = subparsers.add_parser(
        "note",
        help="draft a contact note with a local OpenAI-compatible endpoint",
    )
    note.add_argument("id", type=int, help="contact ID")
    note.add_argument(
        "--endpoint",
        default=None,
        help="endpoint base URL (default: $HAMLOG_LLM_ENDPOINT or http://localhost:11434/v1)",
    )
    note.add_argument(
        "--model",
        default=None,
        help="model name (default: $HAMLOG_LLM_MODEL or llama3.2)",
    )
    note.add_argument("--timeout", type=_positive_float, default=30.0, help="request timeout in seconds")
    note.add_argument("--save", action="store_true", help="append the drafted note to the contact")
    note.add_argument("--dry-run", action="store_true", help="print the prompt without contacting the endpoint")
    note.set_defaults(func=cmd_note)

    delete = subparsers.add_parser("delete", help="delete one contact")
    delete.add_argument("id", type=int, help="contact ID")
    delete.add_argument("--yes", action="store_true", help="confirm deletion")
    delete.set_defaults(func=cmd_delete)

    return parser


def cmd_add(args: argparse.Namespace, db: Database) -> int:
    contact = Contact.create(
        callsign=args.callsign,
        qso_date=args.date,
        band=args.band,
        mode=args.mode,
        rst=args.rst,
        qsl=args.qsl,
        rst_sent=args.rst_sent,
        rst_rcvd=args.rst_rcvd,
        country=args.country,
        state=args.state,
        grid=args.grid,
        notes=args.notes,
    )
    saved = db.add(contact)
    print(
        f"Logged contact #{saved.id}: {saved.callsign} on {saved.qso_date.isoformat()}, "
        f"{saved.band} {saved.mode}, RST {saved.rst_rcvd}, QSL {saved.qsl}."
    )
    return 0


def cmd_import_csv(args: argparse.Namespace, db: Database) -> int:
    try:
        result = read_csv_contacts(args.file, delimiter=args.delimiter)
    except CsvImportError as exc:
        print(f"Could not import {args.file}: {exc}", file=sys.stderr)
        return 1

    for issue in result.issues[:10]:
        print(f"Row {issue.row}: {issue.message}", file=sys.stderr)
    if len(result.issues) > 10:
        print(f"... and {len(result.issues) - 10} more issue(s).", file=sys.stderr)

    if not args.dry_run and result.contacts:
        db.add_many(result.contacts)

    verb = "Would import" if args.dry_run else "Imported"
    print(f"{verb} {len(result.contacts)} of {result.total_rows} contact(s) from {args.file}.")
    if result.issues:
        print(f"Skipped {len(result.issues)} row(s) with errors.", file=sys.stderr)
        return 1
    return 0


def _format_contacts(contacts: list[Contact]) -> str:
    headers = ["ID", "Date", "Callsign", "Band", "Mode", "RST", "QSL", "State", "Country"]
    rows: list[list[str]] = []
    for contact in contacts:
        rst = (
            contact.rst_rcvd
            if contact.rst_sent == contact.rst_rcvd
            else f"{contact.rst_sent}/{contact.rst_rcvd}"
        )
        rows.append(
            [
                str(contact.id or ""),
                contact.qso_date.isoformat(),
                contact.callsign,
                contact.band,
                contact.mode,
                rst,
                contact.qsl,
                contact.state or "-",
                contact.country or "-",
            ]
        )
    widths = [
        max([len(headers[index])] + [len(row[index]) for row in rows])
        for index in range(len(headers))
    ]
    lines = [
        "  ".join(header.ljust(widths[index]) for index, header in enumerate(headers)).rstrip(),
        "  ".join("-" * width for width in widths),
    ]
    for row in rows:
        lines.append(
            "  ".join(value.ljust(widths[index]) for index, value in enumerate(row)).rstrip()
        )
    return "\n".join(lines)


def cmd_list(args: argparse.Namespace, db: Database) -> int:
    contacts = db.list(
        band=args.band,
        mode=args.mode,
        qsl=args.qsl,
        callsign=args.callsign,
        limit=args.limit,
    )
    if not contacts:
        print("No contacts found.")
        print(
            "Add one with: hamlog add --callsign K1ABC --date 2026-12-01 "
            "--band 20m --mode SSB --rst 59"
        )
        return 0
    print(_format_contacts(contacts))
    return 0


def cmd_show(args: argparse.Namespace, db: Database) -> int:
    contact = db.get(args.id)
    if contact is None:
        print(f"No contact with ID {args.id}.", file=sys.stderr)
        return 1
    print(f"Contact #{contact.id}")
    print(f"  Callsign: {contact.callsign}")
    print(f"  Date: {contact.qso_date.isoformat()}")
    print(f"  Band: {contact.band}")
    print(f"  Mode: {contact.mode}")
    print(f"  RST sent: {contact.rst_sent}")
    print(f"  RST received: {contact.rst_rcvd}")
    print(f"  QSL: {contact.qsl}")
    print(f"  Country: {contact.country or '-'}")
    print(f"  State: {contact.state or '-'}")
    print(f"  Grid: {contact.grid or '-'}")
    if contact.notes:
        print("  Notes:")
        for line in contact.notes.splitlines():
            print(f"    {line}")
    else:
        print("  Notes: -")
    print(f"  Logged: {contact.created_at or '-'}")
    return 0


def cmd_qsl(args: argparse.Namespace, db: Database) -> int:
    if not db.update_qsl(args.id, args.status):
        print(f"No contact with ID {args.id}.", file=sys.stderr)
        return 1
    print(f"Contact #{args.id} QSL status updated to {args.status}.")
    return 0


def cmd_export(args: argparse.Namespace, db: Database) -> int:
    contacts = db.all()
    text = export_adif(contacts) if args.format == "adif" else render_markdown(contacts)
    if args.output:
        output_path = Path(args.output).expanduser()
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(text, encoding="utf-8")
        print(f"Wrote {len(contacts)} contact(s) to {output_path} as {args.format}.")
    else:
        print(text, end="")
    return 0


def cmd_awards(args: argparse.Namespace, db: Database) -> int:
    contacts = db.all()
    summary = summarize(contacts)
    if summary.total_contacts == 0:
        print("No contacts logged yet. Add one with:")
        print(
            "  hamlog add --callsign K1ABC --date 2026-12-01 "
            "--band 20m --mode SSB --rst 59 --country \"United States\" --state IN"
        )
        return 0

    print(f"Awards progress for {summary.total_contacts} contact(s)")
    print()
    headers = ["Award", "Worked", "Confirmed", "Target"]
    rows = [
        ["DXCC", str(summary.dxcc_worked), str(summary.dxcc_confirmed), str(DXCC_TARGET)],
        ["WAS", str(summary.was_worked), str(summary.was_confirmed), str(WAS_TARGET)],
        ["VUCC", str(summary.vucc_worked), str(summary.vucc_confirmed), "-"],
    ]
    widths = [
        max([len(headers[index])] + [len(row[index]) for row in rows])
        for index in range(len(headers))
    ]
    print("  ".join(header.ljust(widths[index]) for index, header in enumerate(headers)))
    print("  ".join("-" * width for width in widths))
    for row in rows:
        print("  ".join(value.ljust(widths[index]) for index, value in enumerate(row)))
    print()
    print("QSL: " + ", ".join(f"{status} {count}" for status, count in summary.qsl_counts.items()))
    print("Bands: " + ", ".join(f"{band} {count}" for band, count in summary.band_counts.items()))
    print("Modes: " + ", ".join(f"{mode} {count}" for mode, count in summary.mode_counts.items()))
    missing_fields = []
    if summary.missing_country:
        missing_fields.append("--country")
    if summary.missing_state:
        missing_fields.append("--state")
    if summary.missing_grid:
        missing_fields.append("--grid")
    if missing_fields:
        print()
        print(
            "Tip: add "
            + ", ".join(missing_fields)
            + " to some contacts to make DXCC, WAS, and VUCC tracking more complete."
        )
    print()
    print("Note: DC counts as Maryland for WAS. VUCC has no single target; it is band-specific.")
    return 0


def cmd_note(args: argparse.Namespace, db: Database) -> int:
    contact = db.get(args.id)
    if contact is None:
        print(f"No contact with ID {args.id}.", file=sys.stderr)
        return 1
    if args.dry_run:
        print("Prompt that would be sent:")
        print()
        print(build_prompt(contact))
        print()
        print("No request sent (--dry-run).")
        return 0

    try:
        note = draft_note(
            contact,
            endpoint=args.endpoint,
            model=args.model,
            timeout=args.timeout,
        )
    except NoteDraftError as exc:
        print(f"Could not draft note: {exc}", file=sys.stderr)
        return 1

    print(note)
    if args.save:
        combined = f"{contact.notes}\n\n{note}".strip() if contact.notes else note
        try:
            db.update_notes(contact.id, combined)
        except ValidationError as exc:
            print(f"Note drafted but not saved: {exc}", file=sys.stderr)
            return 1
        print()
        print(f"Saved note to contact #{contact.id}.")
    return 0


def cmd_delete(args: argparse.Namespace, db: Database) -> int:
    if not args.yes:
        print(f"Refusing to delete contact #{args.id} without --yes.", file=sys.stderr)
        return 1
    if not db.delete(args.id):
        print(f"No contact with ID {args.id}.", file=sys.stderr)
        return 1
    print(f"Deleted contact #{args.id}.")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if not hasattr(args, "func"):
        parser.print_help()
        return 0
    try:
        with Database(args.db) as db:
            return args.func(args, db)
    except ValidationError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2
    except sqlite3.Error as exc:
        print(f"Database error: {exc}", file=sys.stderr)
        return 1
    except OSError as exc:
        print(f"File error: {exc}", file=sys.stderr)
        return 1
