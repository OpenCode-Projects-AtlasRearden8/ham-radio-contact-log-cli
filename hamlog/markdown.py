"""Human-readable Markdown export."""

from __future__ import annotations

from datetime import date

from .awards import DXCC_TARGET, WAS_TARGET, summarize
from .models import Contact


def _cell(value: object) -> str:
    text = str(value).replace("\r", " ").replace("\n", "<br>").replace("|", "\\|").strip()
    return text or "-"


def _rst(contact: Contact) -> str:
    if contact.rst_sent == contact.rst_rcvd:
        return contact.rst_rcvd
    return f"{contact.rst_sent}/{contact.rst_rcvd}"


def render_markdown(contacts: list[Contact], generated_on: date | None = None) -> str:
    generated = generated_on or date.today()
    summary = summarize(contacts)
    ordered = sorted(contacts, key=lambda item: (item.qso_date, item.id or 0))

    lines = [
        "# Ham Radio Contact Log",
        "",
        f"Generated {generated.isoformat()} by hamlog.",
        "",
        "## Summary",
        "",
        f"- **Total contacts:** {summary.total_contacts}",
        f"- **Unique callsigns:** {summary.unique_callsigns}",
        f"- **QSL confirmed:** {summary.qsl_counts.get('confirmed', 0)}",
        f"- **DXCC:** {summary.dxcc_worked} worked / {summary.dxcc_confirmed} confirmed "
        f"(target {DXCC_TARGET})",
        f"- **WAS:** {summary.was_worked} worked / {summary.was_confirmed} confirmed "
        f"(target {WAS_TARGET})",
        f"- **VUCC grids:** {summary.vucc_worked} worked / {summary.vucc_confirmed} confirmed",
        "",
        "## Contacts",
        "",
        "| ID | Date | Callsign | Band | Mode | RST | QSL | State | Country | Grid | Notes |",
        "|---:|---|---|---|---|---|---|---|---|---|---|",
    ]

    for contact in ordered:
        lines.append(
            "| "
            + " | ".join(
                [
                    _cell(contact.id if contact.id is not None else ""),
                    _cell(contact.qso_date.isoformat()),
                    _cell(contact.callsign),
                    _cell(contact.band),
                    _cell(contact.mode),
                    _cell(_rst(contact)),
                    _cell(contact.qsl),
                    _cell(contact.state),
                    _cell(contact.country),
                    _cell(contact.grid),
                    _cell(contact.notes),
                ]
            )
            + " |"
        )

    return "\n".join(lines) + "\n"
