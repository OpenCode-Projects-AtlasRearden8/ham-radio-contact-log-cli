"""Contact model shared by the CLI, storage, and exporters."""

from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import date, datetime, timezone
from typing import Any

from .validation import (
    normalize_band,
    normalize_callsign,
    normalize_country,
    normalize_grid,
    normalize_mode,
    normalize_notes,
    normalize_qsl,
    normalize_rst,
    normalize_state,
    parse_date,
)


def utc_timestamp() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


@dataclass(frozen=True)
class Contact:
    """A single logged amateur radio contact."""

    callsign: str
    qso_date: date
    band: str
    mode: str
    rst_sent: str
    rst_rcvd: str
    qsl: str = "none"
    country: str = ""
    state: str = ""
    grid: str = ""
    notes: str = ""
    id: int | None = None
    created_at: str = ""

    @classmethod
    def create(
        cls,
        *,
        callsign: str,
        qso_date: str | date,
        band: str,
        mode: str,
        rst: str,
        qsl: str = "none",
        rst_sent: str | None = None,
        rst_rcvd: str | None = None,
        country: str = "",
        state: str = "",
        grid: str = "",
        notes: str = "",
    ) -> "Contact":
        base_report = normalize_rst(rst, "rst")
        sent = normalize_rst(rst_sent, "rst_sent") if rst_sent else base_report
        received = normalize_rst(rst_rcvd, "rst_rcvd") if rst_rcvd else base_report
        return cls(
            callsign=normalize_callsign(callsign),
            qso_date=parse_date(qso_date),
            band=normalize_band(band),
            mode=normalize_mode(mode),
            rst_sent=sent,
            rst_rcvd=received,
            qsl=normalize_qsl(qsl),
            country=normalize_country(country),
            state=normalize_state(state),
            grid=normalize_grid(grid),
            notes=normalize_notes(notes),
            created_at=utc_timestamp(),
        )

    def with_id(self, contact_id: int) -> "Contact":
        return replace(self, id=contact_id)

    def to_row(self) -> dict[str, Any]:
        return {
            "callsign": self.callsign,
            "qso_date": self.qso_date.isoformat(),
            "band": self.band,
            "mode": self.mode,
            "rst_sent": self.rst_sent,
            "rst_rcvd": self.rst_rcvd,
            "qsl": self.qsl,
            "country": self.country,
            "state": self.state,
            "grid": self.grid,
            "notes": self.notes,
            "created_at": self.created_at,
        }

    @classmethod
    def from_row(cls, row: Any) -> "Contact":
        return cls(
            id=row["id"],
            callsign=row["callsign"],
            qso_date=date.fromisoformat(row["qso_date"]),
            band=row["band"],
            mode=row["mode"],
            rst_sent=row["rst_sent"],
            rst_rcvd=row["rst_rcvd"],
            qsl=row["qsl"],
            country=row["country"] or "",
            state=row["state"] or "",
            grid=row["grid"] or "",
            notes=row["notes"] or "",
            created_at=row["created_at"] or "",
        )
