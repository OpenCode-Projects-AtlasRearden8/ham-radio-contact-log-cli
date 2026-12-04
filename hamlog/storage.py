"""Local SQLite storage for ham radio contacts."""

from __future__ import annotations

import sqlite3
from pathlib import Path

from .models import Contact
from .validation import (
    normalize_band,
    normalize_mode,
    normalize_notes,
    normalize_qsl,
)


class Database:
    """A small wrapper around a SQLite contact log."""

    def __init__(self, path: str | Path = "~/.hamlog/hamlog.db"):
        raw_path = str(path)
        if raw_path == ":memory:":
            self.path = raw_path
        else:
            expanded = Path(raw_path).expanduser()
            expanded.parent.mkdir(parents=True, exist_ok=True)
            self.path = str(expanded)
        self.connection = sqlite3.connect(self.path)
        self.connection.row_factory = sqlite3.Row
        self._initialize()

    def _initialize(self) -> None:
        self.connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS contacts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                callsign TEXT NOT NULL,
                qso_date TEXT NOT NULL,
                band TEXT NOT NULL,
                mode TEXT NOT NULL,
                rst_sent TEXT NOT NULL,
                rst_rcvd TEXT NOT NULL,
                qsl TEXT NOT NULL DEFAULT 'none',
                country TEXT NOT NULL DEFAULT '',
                state TEXT NOT NULL DEFAULT '',
                grid TEXT NOT NULL DEFAULT '',
                notes TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL DEFAULT ''
            );
            CREATE INDEX IF NOT EXISTS idx_contacts_callsign ON contacts(callsign);
            CREATE INDEX IF NOT EXISTS idx_contacts_qso_date ON contacts(qso_date);
            CREATE INDEX IF NOT EXISTS idx_contacts_band ON contacts(band);
            """
        )
        self.connection.commit()

    def close(self) -> None:
        self.connection.close()

    def __enter__(self) -> "Database":
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.close()

    def _insert(self, contact: Contact) -> Contact:
        row = contact.to_row()
        cursor = self.connection.execute(
            """
            INSERT INTO contacts (
                callsign, qso_date, band, mode, rst_sent, rst_rcvd,
                qsl, country, state, grid, notes, created_at
            ) VALUES (
                :callsign, :qso_date, :band, :mode, :rst_sent, :rst_rcvd,
                :qsl, :country, :state, :grid, :notes, :created_at
            )
            """,
            row,
        )
        return contact.with_id(int(cursor.lastrowid))

    def add(self, contact: Contact) -> Contact:
        saved = self._insert(contact)
        self.connection.commit()
        return saved

    def add_many(self, contacts: list[Contact]) -> list[Contact]:
        saved: list[Contact] = []
        try:
            for contact in contacts:
                saved.append(self._insert(contact))
            self.connection.commit()
        except Exception:
            self.connection.rollback()
            raise
        return saved

    def get(self, contact_id: int) -> Contact | None:
        row = self.connection.execute(
            "SELECT * FROM contacts WHERE id = ?", (contact_id,)
        ).fetchone()
        return Contact.from_row(row) if row else None

    def list(
        self,
        *,
        band: str | None = None,
        mode: str | None = None,
        qsl: str | None = None,
        callsign: str | None = None,
        limit: int | None = None,
    ) -> list[Contact]:
        clauses: list[str] = []
        params: list[object] = []
        if band:
            clauses.append("band = ?")
            params.append(normalize_band(band))
        if mode:
            clauses.append("mode = ?")
            params.append(normalize_mode(mode))
        if qsl:
            clauses.append("qsl = ?")
            params.append(normalize_qsl(qsl))
        if callsign:
            clauses.append("UPPER(callsign) LIKE ?")
            params.append(f"%{callsign.strip().upper()}%")

        sql = "SELECT * FROM contacts"
        if clauses:
            sql += " WHERE " + " AND ".join(clauses)
        sql += " ORDER BY qso_date DESC, id DESC"
        if limit is not None:
            sql += " LIMIT ?"
            params.append(limit)

        rows = self.connection.execute(sql, params).fetchall()
        return [Contact.from_row(row) for row in rows]

    def all(self) -> list[Contact]:
        return self.list()

    def update_qsl(self, contact_id: int, status: str) -> bool:
        cursor = self.connection.execute(
            "UPDATE contacts SET qsl = ? WHERE id = ?",
            (normalize_qsl(status), contact_id),
        )
        self.connection.commit()
        return cursor.rowcount > 0

    def update_notes(self, contact_id: int, notes: str) -> bool:
        cursor = self.connection.execute(
            "UPDATE contacts SET notes = ? WHERE id = ?",
            (normalize_notes(notes), contact_id),
        )
        self.connection.commit()
        return cursor.rowcount > 0

    def delete(self, contact_id: int) -> bool:
        cursor = self.connection.execute("DELETE FROM contacts WHERE id = ?", (contact_id,))
        self.connection.commit()
        return cursor.rowcount > 0
