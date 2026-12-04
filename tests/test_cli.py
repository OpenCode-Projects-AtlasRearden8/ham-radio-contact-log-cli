import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from hamlog.cli import main


def add_contact(db, callsign="K1ABC", date="2026-12-01", band="20m", mode="SSB", rst="59", **extra):
    args = [
        "--db",
        str(db),
        "add",
        "--callsign",
        callsign,
        "--date",
        date,
        "--band",
        band,
        "--mode",
        mode,
        "--rst",
        rst,
    ]
    for key, value in extra.items():
        args.extend([f"--{key.replace('_', '-')}", str(value)])
    return main(args)


def test_cli_add_list_show_qsl_awards_and_exports(tmp_path, capsys):
    db = tmp_path / "contacts.db"
    assert add_contact(db, country="United States", state="IN", grid="EM69") == 0
    out = capsys.readouterr().out
    assert "Logged contact #1: K1ABC" in out

    assert (
        add_contact(
            db,
            callsign="W9XYZ",
            date="2026-12-02",
            band="40m",
            mode="CW",
            rst="599",
            qsl="confirmed",
            country="United States",
            state="IN",
            grid="EM69",
        )
        == 0
    )
    capsys.readouterr()

    assert main(["--db", str(db), "list"]) == 0
    out = capsys.readouterr().out
    assert "K1ABC" in out
    assert "W9XYZ" in out
    assert "Callsign" in out

    assert main(["--db", str(db), "list", "--band", "40m"]) == 0
    out = capsys.readouterr().out
    assert "W9XYZ" in out
    assert "K1ABC" not in out

    assert main(["--db", str(db), "list", "--qsl", "confirmed"]) == 0
    out = capsys.readouterr().out
    assert "W9XYZ" in out
    assert "K1ABC" not in out

    assert main(["--db", str(db), "show", "1"]) == 0
    out = capsys.readouterr().out
    assert "Contact #1" in out
    assert "Callsign: K1ABC" in out
    assert "QSL: none" in out

    assert main(["--db", str(db), "qsl", "1", "--status", "confirmed"]) == 0
    out = capsys.readouterr().out
    assert "updated to confirmed" in out

    assert main(["--db", str(db), "show", "1"]) == 0
    assert "QSL: confirmed" in capsys.readouterr().out

    assert main(["--db", str(db), "awards"]) == 0
    out = capsys.readouterr().out
    assert "Awards progress for 2 contact(s)" in out
    assert "DXCC" in out
    assert "WAS" in out
    assert "VUCC" in out
    assert "DC counts as Maryland for WAS" in out

    adif_path = tmp_path / "exports" / "contacts.adi"
    assert main(["--db", str(db), "export", "adif", "--output", str(adif_path)]) == 0
    out = capsys.readouterr().out
    assert "Wrote 2 contact(s)" in out
    assert "<ADIF_VER:5>3.1.4" in adif_path.read_text(encoding="utf-8")
    assert "<CALL:5>K1ABC" in adif_path.read_text(encoding="utf-8")

    assert main(["--db", str(db), "export", "markdown"]) == 0
    out = capsys.readouterr().out
    assert "# Ham Radio Contact Log" in out
    assert "| 1 | 2026-12-01 | K1ABC |" in out


def test_cli_reports_validation_errors(tmp_path, capsys):
    db = tmp_path / "contacts.db"
    assert add_contact(db, band="11m") == 2
    err = capsys.readouterr().err
    assert "Error: band:" in err

    assert add_contact(db, callsign="not a call") == 2
    err = capsys.readouterr().err
    assert "Error: callsign:" in err


def test_cli_handles_missing_ids(tmp_path, capsys):
    db = tmp_path / "contacts.db"
    assert main(["--db", str(db), "show", "99"]) == 1
    assert "No contact with ID 99" in capsys.readouterr().err

    assert main(["--db", str(db), "qsl", "99", "--status", "sent"]) == 1
    assert "No contact with ID 99" in capsys.readouterr().err

    assert main(["--db", str(db), "delete", "99", "--yes"]) == 1
    assert "No contact with ID 99" in capsys.readouterr().err

    assert main(["--db", str(db), "note", "99", "--dry-run"]) == 1
    assert "No contact with ID 99" in capsys.readouterr().err


def test_cli_delete_requires_confirmation(tmp_path, capsys):
    db = tmp_path / "contacts.db"
    assert add_contact(db) == 0
    capsys.readouterr()

    assert main(["--db", str(db), "delete", "1"]) == 1
    assert "without --yes" in capsys.readouterr().err

    assert main(["--db", str(db), "delete", "1", "--yes"]) == 0
    assert "Deleted contact #1" in capsys.readouterr().out
    assert main(["--db", str(db), "show", "1"]) == 1


def test_cli_note_dry_run_does_not_need_network(tmp_path, capsys):
    db = tmp_path / "contacts.db"
    assert add_contact(db) == 0
    capsys.readouterr()

    assert main(["--db", str(db), "note", "1", "--dry-run"]) == 0
    out = capsys.readouterr().out
    assert "Prompt that would be sent" in out
    assert "K1ABC" in out
    assert "No request sent" in out


def test_cli_note_drafts_and_saves_with_local_server(tmp_path, capsys):
    db = tmp_path / "contacts.db"
    assert add_contact(db) == 0
    capsys.readouterr()

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            length = int(self.headers["Content-Length"])
            self.rfile.read(length)
            response = json.dumps(
                {"choices": [{"message": {"content": "Saved local note."}}]}
            ).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(response)))
            self.end_headers()
            self.wfile.write(response)

        def log_message(self, *args):
            return None

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        port = server.server_address[1]
        assert (
            main(
                [
                    "--db",
                    str(db),
                    "note",
                    "1",
                    "--endpoint",
                    f"http://127.0.0.1:{port}/v1",
                    "--save",
                ]
            )
            == 0
        )
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)

    out = capsys.readouterr().out
    assert "Saved local note." in out
    assert "Saved note to contact #1" in out

    assert main(["--db", str(db), "show", "1"]) == 0
    assert "Saved local note." in capsys.readouterr().out


def test_cli_lists_empty_log_with_hint(tmp_path, capsys):
    db = tmp_path / "contacts.db"
    assert main(["--db", str(db), "list"]) == 0
    out = capsys.readouterr().out
    assert "No contacts found." in out
    assert "hamlog add" in out


def test_cli_awards_empty_log_with_hint(tmp_path, capsys):
    db = tmp_path / "contacts.db"
    assert main(["--db", str(db), "awards"]) == 0
    out = capsys.readouterr().out
    assert "No contacts logged yet." in out


def test_cli_without_command_prints_help(tmp_path, capsys):
    assert main(["--db", str(tmp_path / "contacts.db")]) == 0
    out = capsys.readouterr().out
    assert "usage: hamlog" in out


def test_cli_import_csv(tmp_path, capsys):
    db = tmp_path / "contacts.db"
    csv_path = tmp_path / "contacts.csv"
    csv_path.write_text(
        "callsign,date,band,mode,rst,qsl,country,state,grid,notes\n"
        "K1ABC,2026-12-01,20m,SSB,59,confirmed,United States,IN,EM69,First contact\n"
        "W9XYZ,20261202,40m,cw,5nn,sent,United States,IN,EM69,\n",
        encoding="utf-8",
    )

    assert main(["--db", str(db), "import-csv", str(csv_path)]) == 0
    out = capsys.readouterr().out
    assert "Imported 2 of 2 contact(s)" in out

    assert main(["--db", str(db), "list"]) == 0
    out = capsys.readouterr().out
    assert "K1ABC" in out
    assert "W9XYZ" in out


def test_cli_import_csv_dry_run_does_not_save(tmp_path, capsys):
    db = tmp_path / "contacts.db"
    csv_path = tmp_path / "contacts.csv"
    csv_path.write_text(
        "callsign,date,band,mode,rst\nK1ABC,2026-12-01,20m,SSB,59\n",
        encoding="utf-8",
    )

    assert main(["--db", str(db), "import-csv", str(csv_path), "--dry-run"]) == 0
    out = capsys.readouterr().out
    assert "Would import 1 of 1 contact(s)" in out

    assert main(["--db", str(db), "list"]) == 0
    assert "No contacts found." in capsys.readouterr().out


def test_cli_import_csv_reports_bad_rows_and_keeps_good_rows(tmp_path, capsys):
    db = tmp_path / "contacts.db"
    csv_path = tmp_path / "contacts.csv"
    csv_path.write_text(
        "callsign,date,band,mode,rst\n"
        "K1ABC,2026-12-01,20m,SSB,59\n"
        "BAD,2026-13-01,20m,SSB,59\n",
        encoding="utf-8",
    )

    assert main(["--db", str(db), "import-csv", str(csv_path)]) == 1
    captured = capsys.readouterr()
    assert "Imported 1 of 2 contact(s)" in captured.out
    assert "Row 3:" in captured.err
    assert "Skipped 1 row(s) with errors" in captured.err


def test_cli_import_csv_rejects_missing_columns(tmp_path, capsys):
    db = tmp_path / "contacts.db"
    csv_path = tmp_path / "contacts.csv"
    csv_path.write_text("callsign,date\nK1ABC,2026-12-01\n", encoding="utf-8")

    assert main(["--db", str(db), "import-csv", str(csv_path)]) == 1
    err = capsys.readouterr().err
    assert "missing required column(s)" in err


def test_cli_import_csv_accepts_named_delimiter(tmp_path, capsys):
    db = tmp_path / "contacts.db"
    csv_path = tmp_path / "contacts.csv"
    csv_path.write_text(
        "callsign;date;band;mode;rst\nK1ABC;2026-12-01;20m;SSB;59\n",
        encoding="utf-8",
    )

    assert main(["--db", str(db), "import-csv", str(csv_path), "--delimiter", "semicolon"]) == 0
    assert "Imported 1 of 1 contact(s)" in capsys.readouterr().out
