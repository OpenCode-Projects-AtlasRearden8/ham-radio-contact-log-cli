# hamlog status

## What was built

`hamlog` is a local-first Python CLI for amateur radio operators who keep contacts
in paper notebooks and scattered spreadsheets. It stores contacts in SQLite and
supports:

- Adding contacts with callsign, date, band, mode, signal report, QSL status,
  country/DXCC entity, US state, Maidenhead grid, and notes.
- Importing CSV exports from spreadsheets, with flexible header aliases,
  delimiter choices, a dry-run mode, and row-level error reports.
- Validation and normalization for callsigns, dates, bands, modes, RST reports,
  QSL statuses, US states, grid squares, country names, and notes.
- Listing, filtering, showing, updating QSL status, and deleting contacts.
- ADIF 3.1.4 export and Markdown export with a summary table.
- DXCC, WAS, and VUCC award progress, separating worked from confirmed contacts.
- Optional contact-note drafting through an OpenAI-compatible endpoint. Ollama at
  `http://localhost:11434/v1` is the default. `--dry-run` works without a network.
- A local pytest suite that runs offline.

The repository includes `README.md`, `LICENSE` (MIT), `pyproject.toml`, a pytest
suite under `tests/`, and this status file.

## How to run

From the project folder:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
```

Run without installing the console command:

```bash
python -m hamlog --help
```

Add a contact and inspect it:

```bash
hamlog --db contacts.db add \
  --callsign K1ABC \
  --date 2026-12-01 \
  --band 20m \
  --mode SSB \
  --rst 59 \
  --qsl confirmed \
  --country "United States" \
  --state IN \
  --grid EM69 \
  --notes "First POTA contact"

hamlog --db contacts.db import-csv contacts.csv --dry-run
hamlog --db contacts.db import-csv contacts.csv
hamlog --db contacts.db list
hamlog --db contacts.db show 1
hamlog --db contacts.db awards
hamlog --db contacts.db export adif --output contacts.adi
hamlog --db contacts.db export markdown --output contacts.md
```

Draft a note with a local Ollama server:

```bash
ollama serve
ollama pull llama3.2
hamlog --db contacts.db note 1 --dry-run
hamlog --db contacts.db note 1 --save
```

## Verification results

- `python -m pytest`: **152 passed**.
- `python -m pip wheel . --no-build-isolation --no-deps`: wheel built
  successfully (`hamlog-0.1.0-py3-none-any.whl`).
- Manual smoke test: imported two valid CSV rows plus one invalid row, confirmed
  the invalid row was reported while the good rows were saved, listed contacts,
  ran `awards`, exported ADIF and Markdown, and ran `note --dry-run` successfully.
- The ADIF output contains the expected header, length-prefixed fields, proper
  `MODE`/`SUBMODE` handling for USB/LSB, and `<EOR>` record separators.
- The test suite covers validation, storage, CSV import, ADIF, Markdown, awards,
  note prompting, a local OpenAI-compatible test server, and CLI flows. It does
  not require network access.
- A source scan found no unfinished markers and no empty function or class
  bodies.

## Known gaps

- This is a logging and award-progress helper, not a full contest logger. It
  does not store time-on, contest exchange fields, or operator location.
- There is no QRZ, LoTW, eQSL, or Club Log upload integration yet.
- Country/DXCC entity is entered by the user; it is not inferred from the
  callsign prefix.
- WAS is tracked against the 50 US states, with DC counted as Maryland. VUCC is
  shown as unique 4-character grids and has no single target because VUCC is
  band-specific.
- Contacts can be deleted but only QSL status and notes can be edited in place.
- The notes feature requires a reachable OpenAI-compatible endpoint; failure
  messages explain how to start Ollama, but the model itself is not bundled.
- CSV import covers simple spreadsheets, not scanned paper logs, OCR, PDFs, or
  multi-sheet workbooks. Save the sheet you want as a single CSV first.
- There is no importer for existing ADIF logs yet.
