"""Platform hardening, no server needed: error texts, background email
sending, log hygiene, the catch-all 500, subject hashes, TimezoneFinder."""
import asyncio
import json
import logging
import threading
import time
from datetime import datetime

from starlette.middleware.cors import CORSMiddleware

import api_messages as am
import email_service as es
import reading_pass as rp
from security import UnhandledErrorMiddleware


# ─── error texts ─────────────────────────────────────────────────────

def test_error_text_hides_exception_text_in_every_language():
    raw = ValueError("Invalid isoformat string: '1990-13-45' (secret detail)")
    for lang in ("en", "tr", "ru", "zh", "cs", "hi"):
        text = am.error_text(raw, lang)
        assert "isoformat" not in text and "1990-13-45" not in text and text
    assert am.error_text(RuntimeError("db exploded"), "en") == am._EN_FALLBACK["_generic"]


def test_error_text_keeps_our_own_messages():
    e = ValueError("natal must include planets/ascendant data")
    assert am.error_text(e, "en") == str(e)
    assert am.error_text(e, "tr") == am.MESSAGES["tr"][str(e)]
    assert am.error_text(ValueError("Unknown spread: zz"), "en") == "Unknown spread: zz"


def test_new_messages_are_translated():
    keys = [
        "To change your email address, use “Change email”: we'll send a confirmation code to the new address.",
        "We sent a confirmation code to your new email address.",
        "Your email address has been updated.",
        "Please enter your password to delete your account.",
        "Some of the details you entered aren't valid. Please check them and try again.",
        "Person not found", "This reading was unlocked for a different chart. Please start a new reading for this one.",
        "Something went wrong. Please try again.", "Please try again later.",
        "This email is already verified. Please sign in.",
    ]
    for lang in ("tr", "ru", "zh", "cs", "hi"):
        for k in keys:
            assert am.MESSAGES[lang].get(k) and am.MESSAGES[lang][k] != k, (lang, k)


# ─── email: background sending, no raw addresses in logs ─────────────

def test_send_in_background_does_not_wait():
    done = threading.Event()

    def slow_send(*_a, **_k):
        time.sleep(0.5)
        done.set()
        return {"success": True}

    async def handler():
        t = time.perf_counter()
        es.send_in_background(slow_send, "a@b.c", log_ref="user x")
        elapsed = time.perf_counter() - t
        await asyncio.sleep(0.7)
        return elapsed

    elapsed = asyncio.run(handler())
    assert elapsed < 0.1 and done.is_set()


def test_send_failures_are_logged_without_the_address(caplog):
    def failing(*_a, **_k):
        return {"success": False, "error": "provider said no"}

    with caplog.at_level(logging.ERROR, logger="email_service"):
        es.send_in_background(failing, "victim@example.com", log_ref="user 123")
    assert "user 123" in caplog.text and "victim@example.com" not in caplog.text


def test_dev_mode_log_has_no_raw_address(caplog, monkeypatch):
    monkeypatch.setattr(es, "EMAIL_ENABLED", False)
    with caplog.at_level(logging.WARNING, logger="email_service"):
        r = es.send_verification_email("victim@example.com", "123456", "V", lang="en")
    assert r["dev_code"] == "123456"
    assert "victim@example.com" not in caplog.text and es.email_ref("victim@example.com") in caplog.text


def test_change_and_notice_emails_in_every_language():
    for lang in ("en", "tr", "ru", "zh", "cs", "hi"):
        m = es.build_email("654321", "Ada", kind="change", lang=lang)
        assert "654321" in m["subject"] and "654321" in m["html"]
        n = es.build_email_changed_notice("new.person@example.com", "<b>Ada</b>", lang)
        assert "n•••@example.com" in n["text"] and "new.person@" not in n["text"]
        assert "<b>Ada</b>" not in n["html"]                         # name escaped


# ─── catch-all 500 keeps CORS headers ────────────────────────────────

def test_unhandled_error_is_json_500_with_cors():
    async def boom(scope, receive, send):
        raise RuntimeError("kaboom")

    app = CORSMiddleware(UnhandledErrorMiddleware(boom), allow_origins=["https://app.example"],
                         allow_methods=["GET"], allow_headers=["*"])
    sent = []

    async def receive():
        return {"type": "http.request", "body": b"", "more_body": False}

    async def send(message):
        sent.append(message)

    scope = {"type": "http", "method": "GET", "path": "/x", "raw_path": b"/x", "query_string": b"",
             "headers": [(b"origin", b"https://app.example")], "scheme": "http",
             "server": ("t", 80), "client": ("1.2.3.4", 1), "http_version": "1.1", "root_path": ""}
    asyncio.run(app(scope, receive, send))
    start = next(m for m in sent if m["type"] == "http.response.start")
    headers = dict(start["headers"])
    assert start["status"] == 500
    assert headers.get(b"access-control-allow-origin") == b"https://app.example"
    body = json.loads(b"".join(m.get("body", b"") for m in sent if m["type"] == "http.response.body"))
    assert body["success"] is False and body["code"] == "server_error" and "kaboom" not in body["error"]


# ─── subject hashes ──────────────────────────────────────────────────

def test_natal_hash_ignores_name_shape_and_float_noise():
    server = {"planets": {"Sun": {"longitude": 84.123456}, "Moon": {"longitude": 200.5}},
              "ascendant": {"longitude": 1}}
    web = {"planets": {"sun": {"longitude": 84.1234561}, "moon": {"longitude": 200.5000001},
                       "north_node": {"longitude": 3}}}
    assert rp.natal_hash(server) == rp.natal_hash(web)
    other = {"planets": {"Sun": {"longitude": 84.2}, "Moon": {"longitude": 200.5}}}
    assert rp.natal_hash(other) != rp.natal_hash(server)


def test_birth_subject_is_stable():
    a = {"birth_date": "1990-06-15", "birth_time": "14:30", "latitude": 41.0100001,
         "longitude": 28.97, "timezone_offset": 3}
    b = {**a, "latitude": 41.01, "birth_date": "1990-06-15T00:00:00"}
    assert rp.subjects_birth(a) == rp.subjects_birth(b)
    assert rp.subjects_birth(a) != rp.subjects_birth({**a, "birth_time": "14:31"})


# ─── TimezoneFinder: one instance ────────────────────────────────────

def test_timezone_finder_is_created_once():
    import astro_calculator as ac
    first = ac._timezone_finder()
    results = []
    threads = [threading.Thread(target=lambda: results.append(
        ac.get_timezone_for_location(41.01, 28.97, datetime(1990, 6, 15)))) for _ in range(8)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert results == ["UTC+3"] * 8
    assert ac._timezone_finder() is first
