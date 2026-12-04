# hamlog

A friendly, local-first contact log for amateur radio operators. `hamlog` keeps
your contacts in a small SQLite file, checks the fields as you enter them,
exports standard ADIF and readable Markdown, and shows award progress without a
cloud account.

If your log is currently a paper notebook plus a couple of spreadsheets, this is
for you. No accounts, no telemetry, and no API keys are required.

## Features

- Log a contact with callsign, date, band, mode, signal report, and QSL status.
- Import a CSV export from a spreadsheet, with row-level validation messages.
- Validate and normalize common fields before they are saved.
- Filter and inspect contacts from the terminal.
- Export ADIF 3.1.4 for logging software and Markdown for a human-readable log.
- Summarize DXCC, WAS, and VUCC progress, separating worked from confirmed.
- Optionally draft a contact note with a local OpenAI-compatible endpoint
  (Ollama is the default). This is the only feature that uses the network.
- Run offline with only the Python standard library. Tests use `pytest`.

## Requirements

- Python 3.10 or newer
- `pip`
- `pytest` for the test suite (installed through the `dev` extra)

## Install

From the project folder:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
```

On Windows PowerShell:

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
py -m pip install -e ".[dev]"
```

You can also run it without installing the command:

```bash
python -m hamlog --help
```

## Usage

The examples below use a file named `contacts.db` in the current folder. If you
omit `--db`, `hamlog` uses `$HAMLOG_DB` or `~/.hamlog/hamlog.db`.

### Add contacts

```bash
hamlog --db contacts.db add \
  --callsign K1ABC \
  --date 2026-12-01 \
  --band 20m \
  --mode SSB \
  --rst 59 \
  --qsl none \
  --country "United States" \
  --state IN \
  --grid EM69 \
  --notes "First POTA contact from the park"

hamlog --db contacts.db add \
  --callsign VE3XYZ \
  --date 2026-12-02 \
  --band 40m \
  --mode CW \
  --rst 599 \
  --qsl confirmed \
  --country Canada \
  --grid FN03

hamlog --db contacts.db add \
  --callsign W9XYZ \
  --date 2026-12-03 \
  --band 2m \
  --mode FM \
  --rst 59 \
  --qsl sent \
  --country "United States" \
  --state IN \
  --grid EM69
```

`--date` accepts `YYYY-MM-DD` (recommended), compact `YYYYMMDD`, or US-style
`MM/DD/YYYY`. `--rst` sets both sent and received reports; use `--rst-sent` and
`--rst-rcvd` when they differ.

### Import a spreadsheet

Save your spreadsheet as CSV with a header row. Required columns are `callsign`,
`date`, `band`, `mode`, and `rst`. Optional columns are `qsl`, `rst_sent`,
`rst_rcvd`, `country`, `state`, `grid`, and `notes`.

```csv
callsign,date,band,mode,rst,qsl,country,state,grid,notes
K1ABC,2026-12-01,20m,SSB,59,none,United States,IN,EM69,First POTA contact
VE3XYZ,20261202,40m,CW,599,confirmed,Canada,,FN03,
```

Validate first without writing anything:

```bash
hamlog --db contacts.db import-csv contacts.csv --dry-run
```

Then import:

```bash
hamlog --db contacts.db import-csv contacts.csv
```

Column names are forgiving: `Call`, `QSO Date`, `Report`, `QSL Status`, `DXCC`,
`Grid Square`, and `Comment` are recognized too. Use `--delimiter semicolon` for
semicolon-separated files. Invalid rows are skipped and reported with their row
numbers; valid rows are still imported. Excel's UTF-8 BOM is handled automatically.

### List and inspect contacts

```bash
hamlog --db contacts.db list
hamlog --db contacts.db list --band 20m
hamlog --db contacts.db list --qsl confirmed
hamlog --db contacts.db list --callsign K1 --limit 10
hamlog --db contacts.db show 1
```

### Update QSL status

```bash
hamlog --db contacts.db qsl 1 --status confirmed
```

QSL statuses are `none`, `requested`, `sent`, `received`, and `confirmed`.
`received` means a card arrived; `confirmed` means the contact is verified for
award credit. Only `confirmed` counts in the "Confirmed" award columns.

### Export ADIF and Markdown

```bash
hamlog --db contacts.db export adif --output contacts.adi
hamlog --db contacts.db export markdown --output contacts.md
```

Leave off `--output` to print the export to the terminal:

```bash
hamlog --db contacts.db export adif
hamlog --db contacts.db export markdown
```

### See award progress

```bash
hamlog --db contacts.db awards
```

- **DXCC** counts unique countries or DXCC entities, with a target of 100.
- **WAS** counts unique US states, with a target of 50. DC counts as Maryland.
- **VUCC** counts unique 4-character Maidenhead grid squares. VUCC has no single
  target because it is band-specific.
- **Worked** counts every matching contact. **Confirmed** counts contacts whose
  QSL status is `confirmed`.

Add `--country`, `--state`, and `--grid` when you log contacts to make these
summaries more complete.

### Draft a contact note (optional)

Ollama is the default endpoint. Start it and pull a model once:

```bash
ollama serve
ollama pull llama3.2
```

Preview the prompt without sending anything:

```bash
hamlog --db contacts.db note 1 --dry-run
```

Draft a note and print it:

```bash
hamlog --db contacts.db note 1
```

Draft a note and save it to the contact:

```bash
hamlog --db contacts.db note 1 --save
```

Use another OpenAI-compatible endpoint or model:

```bash
hamlog --db contacts.db note 1 \
  --endpoint http://localhost:11434/v1 \
  --model llama3.2
```

You can also set environment variables instead of flags:

```bash
export HAMLOG_LLM_ENDPOINT="http://localhost:11434/v1"
export HAMLOG_LLM_MODEL="llama3.2"
```

If your endpoint requires a token, set `HAMLOG_API_KEY` in your shell. Do not put
secrets in a file in this repository.

### Delete a contact

```bash
hamlog --db contacts.db delete 3 --yes
```

### Field reference

| Field | Required | Accepted values |
|---|---|---|
| Callsign | Yes | Letters and digits, with an optional portable suffix such as `W1AW/P` |
| Date | Yes | `YYYY-MM-DD`, `YYYYMMDD`, or `MM/DD/YYYY` |
| Band | Yes | `2200m`, `630m`, `160m`, `80m`, `60m`, `40m`, `30m`, `20m`, `17m`, `15m`, `12m`, `10m`, `6m`, `2m`, `1.25m`, `70cm`, `33cm`, `23cm`, `13cm`, `6cm`, `3cm`, `1.25cm` |
| Mode | Yes | `AM`, `ATV`, `C4FM`, `CW`, `D-STAR`, `DMR`, `FM`, `FT4`, `FT8`, `JS8`, `LSB`, `MFSK`, `OTHER`, `PACKET`, `PSK31`, `PSK63`, `RTTY`, `SSTV`, `SSB`, `USB` |
| RST | Yes | `59`, `599`, contest shorthand `5NN`, or a digital report from `-30` to `+30` |
| QSL | No | `none` (default), `requested`, `sent`, `received`, `confirmed` |
| Country | No | A country or DXCC entity name, up to 80 characters |
| State | No | A US state code or full name; `DC` is accepted |
| Grid | No | A Maidenhead grid square such as `EM69`, `EM69ab`, or `EM69ab12` |
| Notes | No | Up to 4,000 characters |

Common aliases are accepted too, such as `20` or `20 meters` for `20m`, `ft-8`
for `FT8`, `dstar` for `D-STAR`, `rcvd` for `received`, and `Indiana` for `IN`.

## Privacy and data

- Contacts are stored only in the SQLite file you choose.
- Exports are written only where you ask.
- No command contacts the network except `hamlog note`.
- `hamlog note` sends the selected contact details to the endpoint you configure.
  The default is a local Ollama server at `http://localhost:11434/v1`.
- No API key is required by default, and no secret is stored by `hamlog`.

## Troubleshooting

- **`hamlog: command not found`**: activate the virtual environment, or run
  `python -m hamlog` from the project folder.
- **A band or mode is rejected**: use the canonical values in the field
  reference above. Common aliases such as `20 meters`, `ft-8`, and `dstar` work.
- **Ollama is not reachable**: run `ollama serve` in another terminal, pull the
  model with `ollama pull llama3.2`, and check the `--endpoint` value.
- **A CSV import reports bad rows**: run it again with `--dry-run`, fix the
  reported row numbers, and check that the header has all five required columns.
- **The database is locked**: make sure another `hamlog` command or SQLite
  viewer is not holding the file open, then try again.

## Export details

ADIF export uses ADIF 3.1.4. `USB` and `LSB` are exported as `MODE=SSB` plus a
`SUBMODE` field. QSL status maps to the standard `QSL_SENT` and `QSL_RCVD` flags.
Markdown export includes a summary and one row per contact.

## Development

Run the test suite offline:

```bash
python -m pytest
```

The suite covers validation, storage, CSV import, ADIF and Markdown exports,
award summaries, note prompting, the optional local endpoint, and the CLI.

Project layout:

```text
hamlog/
  adif.py         ADIF export
  awards.py       DXCC, WAS, and VUCC summaries
  cli.py          command-line interface
  importer.py     CSV spreadsheet import
  markdown.py     Markdown export
  models.py       Contact model
  notes.py        optional OpenAI-compatible note drafting
  storage.py      SQLite storage
  validation.py   field checks and normalization
tests/            pytest suite
```

## License and credit

Built by **Asdale Dynamics, LLC**. Copyright (c) 2026 Asdale Dynamics, LLC.

Released under the MIT License. See [LICENSE](LICENSE).
