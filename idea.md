Problem: A POTA activator with three paper logbook pages and two spreadsheets cannot tell which of 120 contacts still need QSL cards or count their 38 states toward Worked All States without hand-tallying every row.
Who: Beginner and intermediate amateur radio operators, especially Technician/General licensees who make 5-50 contacts a month, POTA/SOTA activators, and new contest operators.
Today: They copy paper entries into Excel or QRZ Logbook, retype them into separate ADIF tools, and count states and countries by eye, which causes duplicate QSL requests, lost contacts, and hours of transcription.
Alternatives: QRZ Logbook and N3FJP Amateur Contact Log; QRZ is cloud/account-first with no offline CLI or local Markdown export, while N3FJP is a heavier Windows desktop app that is not scriptable or local-first.
Why this wins: One offline Python CLI keeps contacts in a local SQLite file, validates callsign/date/band/mode/RST/QSL as they are entered, exports ADIF and Markdown, summarizes DXCC/WAS progress, and can draft notes with a local Ollama model without accounts or keys.
VERDICT: BUILD
