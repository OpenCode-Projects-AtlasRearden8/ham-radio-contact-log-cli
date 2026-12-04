"""Field validation and normalization for ham radio contact logs."""

from __future__ import annotations

import re
from datetime import date, datetime


class ValidationError(ValueError):
    """Raised when a contact field cannot be accepted."""

    def __init__(self, field: str, message: str):
        self.field = field
        self.message = message
        super().__init__(f"{field}: {message}" if field else message)


COMMON_BANDS = (
    "2200m",
    "630m",
    "160m",
    "80m",
    "60m",
    "40m",
    "30m",
    "20m",
    "17m",
    "15m",
    "12m",
    "10m",
    "6m",
    "2m",
    "1.25m",
    "70cm",
    "33cm",
    "23cm",
    "13cm",
    "6cm",
    "3cm",
    "1.25cm",
)

_BANDS = set(COMMON_BANDS)
_BAND_ALIASES = {
    "1.2m": "1.25m",
    "0.7m": "70cm",
    "125cm": "1.25m",
    "1.25meter": "1.25m",
    "2meter": "2m",
    "6meter": "6m",
    "10meter": "10m",
    "20meter": "20m",
    "40meter": "40m",
    "80meter": "80m",
}

_COMMON_MODES = (
    "AM",
    "ATV",
    "C4FM",
    "CW",
    "D-STAR",
    "DMR",
    "FM",
    "FT4",
    "FT8",
    "JS8",
    "LSB",
    "MFSK",
    "OTHER",
    "PACKET",
    "PSK31",
    "PSK63",
    "RTTY",
    "SSTV",
    "SSB",
    "USB",
)
_MODES = set(_COMMON_MODES)
_MODE_ALIASES = {
    "DIGITAL": "OTHER",
    "DSTAR": "D-STAR",
    "D_STAR": "D-STAR",
    "FT-4": "FT4",
    "FT-8": "FT8",
    "JS8CALL": "JS8",
    "PHONE": "SSB",
    "PSK": "PSK31",
}

QSL_STATUSES = ("none", "requested", "sent", "received", "confirmed")
_QSL_ALIASES = {
    "": "none",
    "0": "none",
    "n": "none",
    "no": "none",
    "r": "requested",
    "req": "requested",
    "pending": "requested",
    "s": "sent",
    "mailed": "sent",
    "rcvd": "received",
    "recv": "received",
    "c": "confirmed",
    "cfm": "confirmed",
    "cnfm": "confirmed",
    "yes": "confirmed",
}

US_STATES = {
    "AL": "Alabama",
    "AK": "Alaska",
    "AZ": "Arizona",
    "AR": "Arkansas",
    "CA": "California",
    "CO": "Colorado",
    "CT": "Connecticut",
    "DE": "Delaware",
    "FL": "Florida",
    "GA": "Georgia",
    "HI": "Hawaii",
    "ID": "Idaho",
    "IL": "Illinois",
    "IN": "Indiana",
    "IA": "Iowa",
    "KS": "Kansas",
    "KY": "Kentucky",
    "LA": "Louisiana",
    "ME": "Maine",
    "MD": "Maryland",
    "MA": "Massachusetts",
    "MI": "Michigan",
    "MN": "Minnesota",
    "MS": "Mississippi",
    "MO": "Missouri",
    "MT": "Montana",
    "NE": "Nebraska",
    "NV": "Nevada",
    "NH": "New Hampshire",
    "NJ": "New Jersey",
    "NM": "New Mexico",
    "NY": "New York",
    "NC": "North Carolina",
    "ND": "North Dakota",
    "OH": "Ohio",
    "OK": "Oklahoma",
    "OR": "Oregon",
    "PA": "Pennsylvania",
    "RI": "Rhode Island",
    "SC": "South Carolina",
    "SD": "South Dakota",
    "TN": "Tennessee",
    "TX": "Texas",
    "UT": "Utah",
    "VT": "Vermont",
    "VA": "Virginia",
    "WA": "Washington",
    "WV": "West Virginia",
    "WI": "Wisconsin",
    "WY": "Wyoming",
    "DC": "District of Columbia",
}
_STATE_NAMES = {name.casefold(): code for code, name in US_STATES.items()}

_CALLSIGN_RE = re.compile(r"^[A-Z0-9]{1,3}\d[A-Z0-9]{1,6}(?:/[A-Z0-9]{1,6})?$")
_RST_RE = re.compile(r"^[1-5][1-9][1-9]?$")
_DB_REPORT_RE = re.compile(r"^[+-]?(?:0?[0-9]|[12][0-9]|30)$")
_GRID_RE = re.compile(r"^[A-R]{2}[0-9]{2}(?:[A-X]{2}(?:[0-9]{2})?)?$")

_DATE_FORMATS = ("%Y-%m-%d", "%Y/%m/%d", "%Y%m%d", "%m/%d/%Y", "%m/%d/%y", "%m-%d-%Y")


def normalize_callsign(value: str) -> str:
    text = (value or "").strip().upper()
    if not text:
        raise ValidationError("callsign", "enter a callsign such as K1ABC or W1AW/P")
    if len(text) > 15:
        raise ValidationError("callsign", "callsigns must be 15 characters or fewer")
    if not _CALLSIGN_RE.fullmatch(text):
        raise ValidationError(
            "callsign",
            "use letters and digits only, with an optional portable suffix such as W1AW/P",
        )
    if not re.search(r"[A-Z]", text):
        raise ValidationError("callsign", "a callsign must contain at least one letter")
    return text


def parse_date(value: str | date) -> date:
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    text = (value or "").strip()
    if not text:
        raise ValidationError("date", "enter a date such as 2026-12-01")
    for fmt in _DATE_FORMATS:
        try:
            parsed = datetime.strptime(text, fmt).date()
        except ValueError:
            continue
        if 1900 <= parsed.year <= 2100:
            return parsed
    raise ValidationError(
        "date",
        "use YYYY-MM-DD (for example 2026-12-01), YYYYMMDD (20261201), "
        "or MM/DD/YYYY (12/01/2026)",
    )


def normalize_band(value: str) -> str:
    text = (value or "").strip().lower().replace(" ", "")
    for suffix, replacement in (
        ("centimeters", "cm"),
        ("centimeter", "cm"),
        ("meters", "m"),
        ("meter", "m"),
    ):
        if text.endswith(suffix):
            text = text[: -len(suffix)] + replacement
            break
    text = _BAND_ALIASES.get(text, text)
    if text.isdigit() and text in {"160", "80", "60", "40", "30", "20", "17", "15", "12", "10", "6", "2"}:
        text = f"{text}m"
    if text in _BANDS:
        return text
    raise ValidationError(
        "band",
        "use a standard band such as 20m, 40m, 2m, or 70cm (see README for the full list)",
    )


def normalize_mode(value: str) -> str:
    text = (value or "").strip().upper().replace(" ", "").replace("_", "-")
    text = _MODE_ALIASES.get(text, text)
    if text in _MODES:
        return text
    raise ValidationError(
        "mode",
        "use a common mode such as SSB, CW, FM, FT8, FT4, RTTY, or OTHER",
    )


def normalize_rst(value: str, field: str = "rst") -> str:
    text = (value or "").strip().upper().replace(" ", "")
    if text == "5NN":
        return "599"
    if _RST_RE.fullmatch(text):
        return text
    if _DB_REPORT_RE.fullmatch(text):
        return text
    raise ValidationError(
        field,
        "use an RST report such as 59 or 599, contest shorthand 5NN, or a digital report from -30 to +30",
    )


def normalize_qsl(value: str) -> str:
    text = (value or "none").strip().lower().replace("-", "_")
    text = _QSL_ALIASES.get(text, text)
    if text in QSL_STATUSES:
        return text
    raise ValidationError(
        "qsl",
        "use one of: none, requested, sent, received, confirmed",
    )


def normalize_state(value: str) -> str:
    text = (value or "").strip()
    if not text:
        return ""
    if text.upper() in US_STATES:
        return text.upper()
    by_name = _STATE_NAMES.get(text.casefold())
    if by_name:
        return by_name
    raise ValidationError(
        "state",
        "use a two-letter US state code such as IN, or a full state name such as Indiana",
    )


def normalize_grid(value: str) -> str:
    text = (value or "").strip().upper().replace(" ", "")
    if not text:
        return ""
    if _GRID_RE.fullmatch(text):
        return text
    raise ValidationError(
        "grid",
        "use a Maidenhead grid square such as EM69 or EM69ab",
    )


def normalize_country(value: str) -> str:
    text = " ".join((value or "").strip().split())
    if len(text) > 80:
        raise ValidationError("country", "keep the country or DXCC entity under 80 characters")
    if any(ord(char) < 32 for char in text):
        raise ValidationError("country", "use plain text without control characters")
    return text


def normalize_notes(value: str, max_length: int = 4000) -> str:
    text = (value or "").replace("\r\n", "\n").replace("\r", "\n").strip()
    if len(text) > max_length:
        raise ValidationError("notes", f"keep notes under {max_length} characters")
    if any(ord(char) < 32 and char not in "\n\t" for char in text):
        raise ValidationError("notes", "use plain text without control characters")
    return text
