"""Award progress summaries for the local contact log."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass

from .models import Contact
from .validation import QSL_STATUSES

DXCC_TARGET = 100
WAS_TARGET = 50


@dataclass(frozen=True)
class AwardSummary:
    total_contacts: int
    unique_callsigns: int
    dxcc_worked: int
    dxcc_confirmed: int
    was_worked: int
    was_confirmed: int
    vucc_worked: int
    vucc_confirmed: int
    qsl_counts: dict[str, int]
    band_counts: dict[str, int]
    mode_counts: dict[str, int]
    missing_country: int
    missing_state: int
    missing_grid: int


def _country_key(contact: Contact) -> str:
    return contact.country.strip().casefold()


def _state_key(contact: Contact) -> str:
    # ARRL WAS rules count the District of Columbia as Maryland.
    return "MD" if contact.state == "DC" else contact.state


def _grid_key(contact: Contact) -> str:
    return contact.grid[:4]


def summarize(contacts: list[Contact]) -> AwardSummary:
    countries_worked = {_country_key(contact) for contact in contacts if contact.country}
    countries_confirmed = {
        _country_key(contact)
        for contact in contacts
        if contact.country and contact.qsl == "confirmed"
    }
    states_worked = {
        _state_key(contact) for contact in contacts if contact.state
    }
    states_confirmed = {
        _state_key(contact)
        for contact in contacts
        if contact.state and contact.qsl == "confirmed"
    }
    grids_worked = {
        _grid_key(contact) for contact in contacts if len(contact.grid) >= 4
    }
    grids_confirmed = {
        _grid_key(contact)
        for contact in contacts
        if len(contact.grid) >= 4 and contact.qsl == "confirmed"
    }

    qsl_counter = Counter(contact.qsl for contact in contacts)
    qsl_counts = {status: qsl_counter.get(status, 0) for status in QSL_STATUSES}
    band_counts = dict(sorted(Counter(contact.band for contact in contacts).items()))
    mode_counts = dict(sorted(Counter(contact.mode for contact in contacts).items()))

    return AwardSummary(
        total_contacts=len(contacts),
        unique_callsigns=len({contact.callsign for contact in contacts}),
        dxcc_worked=len(countries_worked),
        dxcc_confirmed=len(countries_confirmed),
        was_worked=len(states_worked),
        was_confirmed=len(states_confirmed),
        vucc_worked=len(grids_worked),
        vucc_confirmed=len(grids_confirmed),
        qsl_counts=qsl_counts,
        band_counts=band_counts,
        mode_counts=mode_counts,
        missing_country=sum(1 for contact in contacts if not contact.country),
        missing_state=sum(1 for contact in contacts if not contact.state),
        missing_grid=sum(1 for contact in contacts if not contact.grid),
    )
