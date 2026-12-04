from datetime import date

from hamlog.markdown import render_markdown


def test_render_markdown_includes_summary_table_and_escaped_cells(make_contact):
    contacts = [
        make_contact(
            callsign="K1ABC",
            qso_date="2026-12-02",
            qsl="confirmed",
            country="United States",
            state="IN",
            notes="First | contact\nwith a new line",
        ).with_id(1),
        make_contact(
            callsign="VE3XYZ",
            qso_date="2026-12-01",
            band="40m",
            mode="CW",
            rst="599",
            rst_sent="599",
            rst_rcvd="579",
            qsl="sent",
            country="Canada",
            state="",
            grid="FN03",
        ).with_id(2),
    ]

    text = render_markdown(contacts, generated_on=date(2026, 12, 4))

    assert text.startswith("# Ham Radio Contact Log\n")
    assert "Generated 2026-12-04 by hamlog." in text
    assert "- **Total contacts:** 2" in text
    assert "- **Unique callsigns:** 2" in text
    assert "- **QSL confirmed:** 1" in text
    assert "| ID | Date | Callsign | Band | Mode | RST | QSL | State | Country | Grid | Notes |" in text
    assert "First \\| contact<br>with a new line" in text
    assert "| 1 | 2026-12-02 | K1ABC |" in text
    assert "599/579" in text


def test_render_markdown_handles_empty_log():
    text = render_markdown([], generated_on=date(2026, 12, 4))
    assert "- **Total contacts:** 0" in text
    assert "- **DXCC:** 0 worked / 0 confirmed (target 100)" in text
    assert "| ID | Date | Callsign |" in text
