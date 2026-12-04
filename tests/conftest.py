import pytest

from hamlog.models import Contact


@pytest.fixture
def make_contact():
    def _make(**overrides):
        data = {
            "callsign": "K1ABC",
            "qso_date": "2026-12-01",
            "band": "20m",
            "mode": "SSB",
            "rst": "59",
            "qsl": "none",
            "country": "United States",
            "state": "IN",
            "grid": "EM69",
            "notes": "",
        }
        data.update(overrides)
        return Contact.create(**data)

    return _make
