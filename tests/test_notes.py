import json
import threading
import urllib.error
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

import hamlog.notes as notes_module
from hamlog.notes import NoteDraftError, build_prompt, draft_note


class FakeResponse:
    def __init__(self, payload):
        self.payload = payload

    def read(self):
        return self.payload

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False


def test_build_prompt_includes_contact_details(make_contact):
    contact = make_contact(
        callsign="K1ABC",
        band="20m",
        mode="SSB",
        rst="59",
        country="United States",
        state="IN",
        grid="EM69",
        notes="Park activation",
    )
    prompt = build_prompt(contact)
    assert "K1ABC" in prompt
    assert "2026-12-01" in prompt
    assert "Band: 20m" in prompt
    assert "Mode: SSB" in prompt
    assert "Signal report sent/received: 59 / 59" in prompt
    assert "Country: United States" in prompt
    assert "State: IN" in prompt
    assert "Grid: EM69" in prompt
    assert "Park activation" in prompt


def test_build_prompt_omits_empty_optional_fields(make_contact):
    contact = make_contact(country="", state="", grid="", notes="")
    prompt = build_prompt(contact)
    assert "Country:" not in prompt
    assert "State:" not in prompt
    assert "Grid:" not in prompt
    assert "Existing notes" not in prompt


def test_draft_note_with_local_openai_compatible_server(make_contact):
    class Handler(BaseHTTPRequestHandler):
        last_path = None
        last_body = None

        def do_POST(self):
            length = int(self.headers["Content-Length"])
            Handler.last_path = self.path
            Handler.last_body = json.loads(self.rfile.read(length))
            response = json.dumps(
                {"choices": [{"message": {"content": "A friendly contact note. 73!"}}]}
            ).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(response)))
            self.end_headers()
            self.wfile.write(response)

        def log_message(self, *args):
            return None

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        port = server.server_address[1]
        note = draft_note(
            make_contact(),
            endpoint=f"http://127.0.0.1:{port}/v1/",
            model="test-model",
            timeout=5,
        )
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)

    assert note == "A friendly contact note. 73!"
    assert Handler.last_path == "/v1/chat/completions"
    assert Handler.last_body["model"] == "test-model"
    assert Handler.last_body["messages"][0]["role"] == "system"
    assert "K1ABC" in Handler.last_body["messages"][1]["content"]


def test_draft_note_http_error(monkeypatch, make_contact):
    def fake_urlopen(*args, **kwargs):
        raise urllib.error.HTTPError("http://example.invalid", 500, "Server Error", {}, None)

    monkeypatch.setattr(notes_module.urllib.request, "urlopen", fake_urlopen)
    with pytest.raises(NoteDraftError, match="HTTP 500"):
        draft_note(make_contact())


def test_draft_note_connection_error(monkeypatch, make_contact):
    def fake_urlopen(*args, **kwargs):
        raise urllib.error.URLError("connection refused")

    monkeypatch.setattr(notes_module.urllib.request, "urlopen", fake_urlopen)
    with pytest.raises(NoteDraftError, match="Could not reach"):
        draft_note(make_contact())


def test_draft_note_timeout(monkeypatch, make_contact):
    def fake_urlopen(*args, **kwargs):
        raise TimeoutError("slow")

    monkeypatch.setattr(notes_module.urllib.request, "urlopen", fake_urlopen)
    with pytest.raises(NoteDraftError, match="timed out"):
        draft_note(make_contact())


def test_draft_note_bad_json(monkeypatch, make_contact):
    monkeypatch.setattr(
        notes_module.urllib.request,
        "urlopen",
        lambda *args, **kwargs: FakeResponse(b"not json"),
    )
    with pytest.raises(NoteDraftError, match="not JSON"):
        draft_note(make_contact())


def test_draft_note_missing_choice(monkeypatch, make_contact):
    monkeypatch.setattr(
        notes_module.urllib.request,
        "urlopen",
        lambda *args, **kwargs: FakeResponse(b'{"choices": []}'),
    )
    with pytest.raises(NoteDraftError, match="did not contain"):
        draft_note(make_contact())


def test_draft_note_empty_content(monkeypatch, make_contact):
    monkeypatch.setattr(
        notes_module.urllib.request,
        "urlopen",
        lambda *args, **kwargs: FakeResponse(b'{"choices": [{"message": {"content": "  "}}]}'),
    )
    with pytest.raises(NoteDraftError, match="empty note"):
        draft_note(make_contact())


def test_draft_note_rejects_invalid_endpoint(make_contact):
    with pytest.raises(NoteDraftError, match="http://"):
        draft_note(make_contact(), endpoint="localhost:11434")
