"""ADIF 3.1.4 export."""

from __future__ import annotations

from .models import Contact


def _text(value: str) -> str:
    return str(value).replace("\r", " ").replace("\n", " ").strip()


def adif_field(name: str, value: object) -> str:
    text = _text(value)
    return f"<{name}:{len(text)}>{text}"


def _mode_fields(contact: Contact) -> list[str]:
    if contact.mode == "USB":
        return [adif_field("MODE", "SSB"), adif_field("SUBMODE", "USB")]
    if contact.mode == "LSB":
        return [adif_field("MODE", "SSB"), adif_field("SUBMODE", "LSB")]
    mode = "DSTAR" if contact.mode == "D-STAR" else contact.mode
    return [adif_field("MODE", mode)]


def _qsl_flags(status: str) -> tuple[str, str]:
    return {
        "none": ("N", "N"),
        "requested": ("R", "N"),
        "sent": ("Y", "N"),
        "received": ("Y", "Y"),
        "confirmed": ("Y", "Y"),
    }.get(status, ("N", "N"))


def contact_to_adif(contact: Contact) -> str:
    sent_flag, received_flag = _qsl_flags(contact.qsl)
    fields = [
        adif_field("CALL", contact.callsign),
        adif_field("QSO_DATE", contact.qso_date.strftime("%Y%m%d")),
        adif_field("BAND", contact.band.upper()),
        *_mode_fields(contact),
        adif_field("RST_SENT", contact.rst_sent),
        adif_field("RST_RCVD", contact.rst_rcvd),
        adif_field("QSL_SENT", sent_flag),
        adif_field("QSL_RCVD", received_flag),
    ]
    if contact.country:
        fields.append(adif_field("COUNTRY", contact.country))
    if contact.state:
        fields.append(adif_field("STATE", contact.state))
    if contact.grid:
        fields.append(adif_field("GRIDSQUARE", contact.grid))
    if contact.notes:
        fields.append(adif_field("NOTES", contact.notes))
    fields.append("<EOR>")
    return "".join(fields)


def export_adif(contacts: list[Contact]) -> str:
    header = "<ADIF_VER:5>3.1.4<PROGRAMID:6>hamlog<EOH>"
    ordered = sorted(contacts, key=lambda item: (item.qso_date, item.id or 0))
    records = [contact_to_adif(contact) for contact in ordered]
    return "\n".join([header, *records]) + "\n"
