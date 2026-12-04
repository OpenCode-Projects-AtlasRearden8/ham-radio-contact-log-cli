from hamlog.awards import DXCC_TARGET, WAS_TARGET, summarize


def test_summarize_counts_worked_and_confirmed(make_contact):
    contacts = [
        make_contact(callsign="K1ABC", country="United States", state="IN", grid="EM69", qsl="confirmed"),
        make_contact(callsign="W9XYZ", country="United States", state="IN", grid="EM69", qsl="sent"),
        make_contact(callsign="VE3XYZ", country="Canada", state="", grid="FN03", qsl="confirmed"),
        make_contact(callsign="K1ABC", country="United States", state="DC", grid="FM19", qsl="confirmed"),
        make_contact(callsign="DL1ABC", country="Germany", state="", grid="JO31", qsl="none"),
    ]

    summary = summarize(contacts)

    assert summary.total_contacts == 5
    assert summary.unique_callsigns == 4
    assert summary.dxcc_worked == 3
    assert summary.dxcc_confirmed == 2
    assert summary.was_worked == 2
    assert summary.was_confirmed == 2
    assert summary.vucc_worked == 4
    assert summary.vucc_confirmed == 3
    assert summary.qsl_counts == {
        "none": 1,
        "requested": 0,
        "sent": 1,
        "received": 0,
        "confirmed": 3,
    }
    assert summary.missing_country == 0
    assert summary.missing_state == 2
    assert summary.missing_grid == 0
    assert summary.band_counts == {"20m": 5}


def test_summarize_handles_empty_log():
    summary = summarize([])
    assert summary.total_contacts == 0
    assert summary.unique_callsigns == 0
    assert summary.dxcc_worked == 0
    assert summary.was_worked == 0
    assert summary.vucc_worked == 0
    assert summary.qsl_counts["none"] == 0


def test_targets_are_standard():
    assert DXCC_TARGET == 100
    assert WAS_TARGET == 50


def test_case_insensitive_country_counting(make_contact):
    contacts = [
        make_contact(country="United States"),
        make_contact(country="united states"),
        make_contact(country="UNITED STATES"),
    ]
    assert summarize(contacts).dxcc_worked == 1
