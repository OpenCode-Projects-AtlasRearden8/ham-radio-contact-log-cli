import re
from datetime import date

from hamlog.models import Contact


def test_contact_create_normalizes_fields_and_defaults(make_contact):
    contact = make_contact()
    assert contact.callsign == "K1ABC"
    assert contact.qso_date == date(2026, 12, 1)
    assert contact.band == "20m"
    assert contact.mode == "SSB"
    assert contact.rst_sent == "59"
    assert contact.rst_rcvd == "59"
    assert contact.qsl == "none"
    assert contact.country == "United States"
    assert contact.state == "IN"
    assert contact.grid == "EM69"
    assert contact.id is None
    assert re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z", contact.created_at)


def test_contact_create_accepts_separate_signal_reports(make_contact):
    contact = make_contact(rst="59", rst_sent="5NN", rst_rcvd="579")
    assert contact.rst_sent == "599"
    assert contact.rst_rcvd == "579"


def test_contact_create_parses_date_object(make_contact):
    contact = make_contact(qso_date=date(2025, 6, 15))
    assert contact.qso_date == date(2025, 6, 15)


def test_contact_with_id_and_row_round_trip(make_contact):
    contact = make_contact(notes="Park activation")
    saved = contact.with_id(7)
    row = saved.to_row()
    assert row["callsign"] == "K1ABC"
    assert row["qso_date"] == "2026-12-01"
    assert row["notes"] == "Park activation"


def test_contact_from_row(make_contact):
    contact = make_contact(notes="Park activation").with_id(7)

    class FakeRow(dict):
        pass

    row = FakeRow(contact.to_row())
    row["id"] = 7
    restored = Contact.from_row(row)
    assert restored == contact
