import re

import pytest

from hamlog.adif import adif_field, export_adif


def parse_adif(text):
    header, body = text.split("<EOH>", 1)
    assert "<ADIF_VER:5>3.1.4" in header
    assert "<PROGRAMID:6>hamlog" in header
    records = []
    for raw_record in body.split("<EOR>"):
        raw_record = raw_record.strip("\n")
        if not raw_record:
            continue
        fields = {}
        position = 0
        while position < len(raw_record):
            match = re.match(r"<([A-Za-z0-9_]+):(\d+)>", raw_record[position:])
            assert match, raw_record[position:]
            name = match.group(1)
            length = int(match.group(2))
            value_start = position + match.end()
            fields[name] = raw_record[value_start : value_start + length]
            position = value_start + length
        records.append(fields)
    return records


def test_adif_field_uses_length_prefix():
    assert adif_field("CALL", "K1ABC") == "<CALL:5>K1ABC"


def test_export_adif_writes_fields_and_orders_records(make_contact):
    later = make_contact(
        callsign="K1ABC",
        qso_date="2026-12-02",
        band="20m",
        mode="USB",
        rst="59",
        qsl="requested",
        country="United States",
        state="IN",
        grid="EM69",
        notes="Line one\nLine two",
    )
    earlier = make_contact(
        callsign="VE3XYZ",
        qso_date="2026-12-01",
        band="40m",
        mode="CW",
        rst="5NN",
        qsl="confirmed",
        country="Canada",
        state="",
        grid="FN03",
    )

    records = parse_adif(export_adif([later, earlier]))

    assert [record["CALL"] for record in records] == ["VE3XYZ", "K1ABC"]
    assert records[0]["QSO_DATE"] == "20261201"
    assert records[0]["BAND"] == "40M"
    assert records[0]["MODE"] == "CW"
    assert records[0]["RST_SENT"] == "599"
    assert records[0]["RST_RCVD"] == "599"
    assert records[0]["QSL_SENT"] == "Y"
    assert records[0]["QSL_RCVD"] == "Y"
    assert records[0]["COUNTRY"] == "Canada"
    assert records[0]["GRIDSQUARE"] == "FN03"
    assert "STATE" not in records[0]

    assert records[1]["BAND"] == "20M"
    assert records[1]["MODE"] == "SSB"
    assert records[1]["SUBMODE"] == "USB"
    assert records[1]["QSL_SENT"] == "R"
    assert records[1]["QSL_RCVD"] == "N"
    assert records[1]["STATE"] == "IN"
    assert records[1]["NOTES"] == "Line one Line two"


@pytest.mark.parametrize(
    ("status", "sent_flag", "received_flag"),
    [
        ("none", "N", "N"),
        ("requested", "R", "N"),
        ("sent", "Y", "N"),
        ("received", "Y", "Y"),
        ("confirmed", "Y", "Y"),
    ],
)
def test_export_adif_qsl_mapping(make_contact, status, sent_flag, received_flag):
    record = parse_adif(export_adif([make_contact(qsl=status)]))[0]
    assert record["QSL_SENT"] == sent_flag
    assert record["QSL_RCVD"] == received_flag


@pytest.mark.parametrize(
    ("mode", "expected_mode", "submode"),
    [("LSB", "SSB", "LSB"), ("USB", "SSB", "USB"), ("D-STAR", "DSTAR", None), ("JS8", "JS8", None)],
)
def test_export_adif_mode_mapping(make_contact, mode, expected_mode, submode):
    record = parse_adif(export_adif([make_contact(mode=mode)]))[0]
    assert record["MODE"] == expected_mode
    assert record.get("SUBMODE") == submode


def test_export_adif_empty_log_is_valid_header():
    assert export_adif([]) == "<ADIF_VER:5>3.1.4<PROGRAMID:6>hamlog<EOH>\n"
