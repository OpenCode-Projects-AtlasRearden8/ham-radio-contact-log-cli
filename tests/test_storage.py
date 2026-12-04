from hamlog.models import Contact
from hamlog.storage import Database


def test_add_get_and_all(tmp_path, make_contact):
    db_path = tmp_path / "nested" / "contacts.db"
    with Database(db_path) as db:
        first = db.add(make_contact(callsign="K1ABC"))
        second = db.add(
            make_contact(callsign="VE3XYZ", qso_date="2026-12-05", band="40m", mode="CW", rst="599")
        )
        assert first.id == 1
        assert second.id == 2
        assert db.get(1).callsign == "K1ABC"
        assert db.get(999) is None
        assert [contact.callsign for contact in db.all()] == ["VE3XYZ", "K1ABC"]
    assert db_path.exists()


def test_list_filters_and_limit(tmp_path, make_contact):
    with Database(tmp_path / "contacts.db") as db:
        db.add(make_contact(callsign="K1ABC", band="20m", mode="SSB", qsl="none"))
        db.add(
            make_contact(
                callsign="K2ABC",
                qso_date="2026-12-02",
                band="40m",
                mode="CW",
                qsl="confirmed",
                rst="599",
            )
        )
        db.add(
            make_contact(
                callsign="W9XYZ",
                qso_date="2026-12-03",
                band="20m",
                mode="FT8",
                qsl="sent",
                rst="-12",
            )
        )

        assert [c.callsign for c in db.list(band="20m")] == ["W9XYZ", "K1ABC"]
        assert [c.callsign for c in db.list(mode="CW")] == ["K2ABC"]
        assert [c.callsign for c in db.list(qsl="confirmed")] == ["K2ABC"]
        assert [c.callsign for c in db.list(callsign="k1")] == ["K1ABC"]
        assert [c.callsign for c in db.list(limit=1)] == ["W9XYZ"]


def test_add_many_contacts(tmp_path, make_contact):
    with Database(tmp_path / "contacts.db") as db:
        saved = db.add_many([make_contact(callsign="K1ABC"), make_contact(callsign="W9XYZ")])
        assert [contact.id for contact in saved] == [1, 2]
        assert [contact.callsign for contact in db.all()] == ["W9XYZ", "K1ABC"]


def test_update_qsl_and_notes(tmp_path, make_contact):
    with Database(tmp_path / "contacts.db") as db:
        saved = db.add(make_contact())
        assert db.update_qsl(saved.id, "confirmed") is True
        assert db.get(saved.id).qsl == "confirmed"
        assert db.update_notes(saved.id, "Updated note") is True
        assert db.get(saved.id).notes == "Updated note"
        assert db.update_qsl(999, "sent") is False
        assert db.update_notes(999, "Missing") is False


def test_delete(tmp_path, make_contact):
    with Database(tmp_path / "contacts.db") as db:
        saved = db.add(make_contact())
        assert db.delete(saved.id) is True
        assert db.get(saved.id) is None
        assert db.delete(saved.id) is False


def test_memory_database_works(make_contact):
    with Database(":memory:") as db:
        saved = db.add(make_contact())
        assert db.get(saved.id).callsign == "K1ABC"
