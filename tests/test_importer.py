from datetime import date

import pytest

from hamlog.importer import CsvImportError, read_csv_contacts


def test_read_csv_imports_valid_rows_and_reports_bad_ones(tmp_path):
    csv_path = tmp_path / "contacts.csv"
    csv_path.write_text(
        "callsign,date,band,mode,rst,qsl,country,state,grid,notes\n"
        'K1ABC,2026-12-01,20m,SSB,59,confirmed,United States,IN,EM69,"First contact"\n'
        "VE3XYZ,20261202,40m,cw,5nn,sent,Canada,,FN03,\n"
        "K1BAD,2026-13-01,20m,SSB,59,,,,,\n",
        encoding="utf-8",
    )

    result = read_csv_contacts(csv_path)

    assert result.total_rows == 3
    assert [contact.callsign for contact in result.contacts] == ["K1ABC", "VE3XYZ"]
    assert result.contacts[0].notes == "First contact"
    assert result.contacts[1].qso_date == date(2026, 12, 2)
    assert result.contacts[1].mode == "CW"
    assert result.contacts[1].rst_rcvd == "599"
    assert len(result.issues) == 1
    assert result.issues[0].row == 4
    assert result.issues[0].message.startswith("date:")


def test_read_csv_accepts_header_aliases(tmp_path):
    csv_path = tmp_path / "contacts.csv"
    csv_path.write_text(
        "Call,QSO Date,Band,Mode,Report,QSL Status,DXCC,Grid Square,Comment\n"
        "K1ABC,2026-12-01,20m,SSB,59,confirmed,United States,EM69,Hello there\n",
        encoding="utf-8",
    )

    result = read_csv_contacts(csv_path)

    assert result.total_rows == 1
    assert len(result.issues) == 0
    contact = result.contacts[0]
    assert contact.callsign == "K1ABC"
    assert contact.qsl == "confirmed"
    assert contact.country == "United States"
    assert contact.grid == "EM69"
    assert contact.notes == "Hello there"


def test_read_csv_handles_semicolon_delimiter(tmp_path):
    csv_path = tmp_path / "contacts.csv"
    csv_path.write_text(
        "callsign;date;band;mode;rst\nK1ABC;2026-12-01;20m;SSB;59\n",
        encoding="utf-8",
    )

    result = read_csv_contacts(csv_path, delimiter=";")

    assert result.total_rows == 1
    assert result.contacts[0].callsign == "K1ABC"


def test_read_csv_skips_blank_rows(tmp_path):
    csv_path = tmp_path / "contacts.csv"
    csv_path.write_text(
        "callsign,date,band,mode,rst\n\nK1ABC,2026-12-01,20m,SSB,59\n\n",
        encoding="utf-8",
    )

    result = read_csv_contacts(csv_path)

    assert result.total_rows == 1
    assert len(result.contacts) == 1


def test_read_csv_handles_excel_bom(tmp_path):
    csv_path = tmp_path / "contacts.csv"
    csv_path.write_text(
        "\ufeffcallsign,date,band,mode,rst\nK1ABC,2026-12-01,20m,SSB,59\n",
        encoding="utf-8",
    )

    result = read_csv_contacts(csv_path)

    assert result.total_rows == 1
    assert result.contacts[0].callsign == "K1ABC"


def test_read_csv_rejects_missing_required_columns(tmp_path):
    csv_path = tmp_path / "contacts.csv"
    csv_path.write_text("callsign,date,band\nK1ABC,2026-12-01,20m\n", encoding="utf-8")

    with pytest.raises(CsvImportError, match="mode, rst"):
        read_csv_contacts(csv_path)


def test_read_csv_rejects_empty_file(tmp_path):
    csv_path = tmp_path / "contacts.csv"
    csv_path.write_text("", encoding="utf-8")

    with pytest.raises(CsvImportError, match="no header"):
        read_csv_contacts(csv_path)


def test_read_csv_rejects_bad_delimiter(tmp_path):
    csv_path = tmp_path / "contacts.csv"
    csv_path.write_text("callsign,date,band,mode,rst\n", encoding="utf-8")

    with pytest.raises(CsvImportError, match="one character"):
        read_csv_contacts(csv_path, delimiter=",,")
