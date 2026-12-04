from datetime import date

import pytest

from hamlog.validation import (
    ValidationError,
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


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("k1abc", "K1ABC"),
        ("w1aw/p", "W1AW/P"),
        ("VP2E/W1ABC", "VP2E/W1ABC"),
        ("GB100ABC", "GB100ABC"),
        ("S50ABC", "S50ABC"),
        ("9A1ABC", "9A1ABC"),
    ],
)
def test_normalize_callsign_accepts_common_shapes(raw, expected):
    assert normalize_callsign(raw) == expected


@pytest.mark.parametrize(
    "raw",
    ["", "   ", "K1 ABC", "KABC", "1234", "K1ABC!", "K1ABC/P/QRP", "THISISCALLISTOOLONG"],
)
def test_normalize_callsign_rejects_bad_values(raw):
    with pytest.raises(ValidationError):
        normalize_callsign(raw)


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("2026-12-01", date(2026, 12, 1)),
        ("2026/12/01", date(2026, 12, 1)),
        ("20261201", date(2026, 12, 1)),
        ("12/01/2026", date(2026, 12, 1)),
        ("12/01/26", date(2026, 12, 1)),
        ("12-01-2026", date(2026, 12, 1)),
    ],
)
def test_parse_date_accepts_documented_formats(raw, expected):
    assert parse_date(raw) == expected


def test_parse_date_accepts_date_objects():
    assert parse_date(date(2026, 12, 1)) == date(2026, 12, 1)


@pytest.mark.parametrize("raw", ["", "not-a-date", "2026-13-01", "12/31/1899"])
def test_parse_date_rejects_bad_values(raw):
    with pytest.raises(ValidationError):
        parse_date(raw)


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("20", "20m"),
        ("20M", "20m"),
        ("70cm", "70cm"),
        ("0.7m", "70cm"),
        ("1.2m", "1.25m"),
        ("2", "2m"),
        ("20meters", "20m"),
        ("70centimeters", "70cm"),
    ],
)
def test_normalize_band_accepts_aliases(raw, expected):
    assert normalize_band(raw) == expected


@pytest.mark.parametrize("raw", ["", "11m", "11meters", "abc", "0"])
def test_normalize_band_rejects_bad_values(raw):
    with pytest.raises(ValidationError):
        normalize_band(raw)


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("ssb", "SSB"),
        ("USB", "USB"),
        ("ft-8", "FT8"),
        ("FT8", "FT8"),
        ("dstar", "D-STAR"),
        ("d-star", "D-STAR"),
        ("digital", "OTHER"),
        ("phone", "SSB"),
    ],
)
def test_normalize_mode_accepts_aliases(raw, expected):
    assert normalize_mode(raw) == expected


@pytest.mark.parametrize("raw", ["", "not-a-mode", "spark"])
def test_normalize_mode_rejects_bad_values(raw):
    with pytest.raises(ValidationError):
        normalize_mode(raw)


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("59", "59"),
        ("599", "599"),
        ("5nn", "599"),
        ("-12", "-12"),
        ("+05", "+05"),
        ("0", "0"),
        ("30", "30"),
        ("-30", "-30"),
    ],
)
def test_normalize_rst_accepts_common_reports(raw, expected):
    assert normalize_rst(raw) == expected


@pytest.mark.parametrize("raw", ["", "60", "500", "0A", "-31", "abc"])
def test_normalize_rst_rejects_bad_values(raw):
    with pytest.raises(ValidationError):
        normalize_rst(raw)


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("", "none"),
        ("N", "none"),
        ("pending", "requested"),
        ("R", "requested"),
        ("mailed", "sent"),
        ("S", "sent"),
        ("rcvd", "received"),
        ("confirmed", "confirmed"),
        ("CFM", "confirmed"),
    ],
)
def test_normalize_qsl_accepts_aliases(raw, expected):
    assert normalize_qsl(raw) == expected


def test_normalize_qsl_rejects_bad_value():
    with pytest.raises(ValidationError):
        normalize_qsl("maybe")


@pytest.mark.parametrize(
    ("raw", "expected"),
    [("in", "IN"), ("Indiana", "IN"), ("DC", "DC"), ("", "")],
)
def test_normalize_state_accepts_codes_and_names(raw, expected):
    assert normalize_state(raw) == expected


@pytest.mark.parametrize("raw", ["XX", "Ontario", "ZZ"])
def test_normalize_state_rejects_bad_values(raw):
    with pytest.raises(ValidationError):
        normalize_state(raw)


@pytest.mark.parametrize(
    ("raw", "expected"),
    [("em69", "EM69"), ("EM69ab", "EM69AB"), ("EM69ab12", "EM69AB12"), ("", "")],
)
def test_normalize_grid_accepts_maidenhead(raw, expected):
    assert normalize_grid(raw) == expected


@pytest.mark.parametrize("raw", ["ZZ99", "EM6", "EM69A", "EM69AB1"])
def test_normalize_grid_rejects_bad_values(raw):
    with pytest.raises(ValidationError):
        normalize_grid(raw)


def test_normalize_country_collapses_spaces():
    assert normalize_country("  United   States  ") == "United States"


def test_normalize_country_collapses_whitespace_and_rejects_long_values():
    assert normalize_country("United\nStates") == "United States"
    with pytest.raises(ValidationError):
        normalize_country("x" * 81)


def test_normalize_notes_cleans_line_endings_and_limits_length():
    assert normalize_notes("  first\r\nsecond  ") == "first\nsecond"
    with pytest.raises(ValidationError):
        normalize_notes("x" * 4001)
    with pytest.raises(ValidationError):
        normalize_notes("bad\x00text")
