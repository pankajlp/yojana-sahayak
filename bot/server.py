#!/usr/bin/env python3
"""WhatsApp webhook server.

    python3 bot/server.py
Endpoints:
    GET  /webhook   Meta's one-time verification (hub.challenge)
    POST /webhook   incoming messages (signature-checked)
    GET  /health    liveness check
    GET  /…         the public website (allow-listed files only, gzipped)
Without WA_TOKEN / WA_PHONE_NUMBER_ID it runs in dry-run mode: replies are logged instead of sent.
"""
import email.utils
import gzip
import json
import logging
import re
import socket
import sys
import threading
import urllib.error
import urllib.parse
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import config  # noqa: E402
import data  # noqa: E402
import voice  # noqa: E402
import whatsapp  # noqa: E402
from engine import Engine, txt  # noqa: E402
from store import Store  # noqa: E402
from texts import T  # noqa: E402

log = logging.getLogger("server")


class Bot:
    def __init__(self, engine, store, client):
        self.engine, self.store, self.client = engine, store, client
        self.pool = ThreadPoolExecutor(max_workers=8)
        self.locks = defaultdict(threading.Lock)  # one conversation step at a time per user

    def submit(self, msg):
        self.pool.submit(self._safe_process, msg)

    def _safe_process(self, msg):
        try:
            self.process(msg)
        except Exception:
            log.exception("failed to handle message %s", msg.get("id"))

    def process(self, msg):
        if not msg.get("id") or not self.store.first_time(msg["id"]):
            return
        wa = msg["from"]
        with self.locks[wa]:
            sess = self.store.get(wa)
            sess["wa"] = wa
            lang = sess.get("lang", "hi")
            text, is_voice = msg.get("text"), False
            if msg.get("media_id"):
                if not voice.enabled():
                    return self.reply(wa, [txt(T[lang]["voice_off"])])
                audio, mime = self.client.download_media(msg["media_id"])
                text = voice.transcribe(audio, mime or msg.get("mime") or "audio/ogg", lang)
                if not text:
                    return self.reply(wa, [txt(T[lang]["voice_fail"])])
                is_voice = True
            elif text is None:
                return self.reply(wa, [txt(T[lang]["unsupported"])])
            out = self.engine.handle(sess, text, voice=is_voice)
            self.store.save(wa, sess)
            log.info("msg %s type=%s state=%s replies=%d", msg["id"][-8:], msg["type"], sess.get("state"), len(out))
            self.reply(wa, out)

    def reply(self, wa, messages):
        for m in messages:
            try:
                self.client.send(wa, m)
            except urllib.error.HTTPError:
                return  # whatsapp.py already logged Meta's reason; the rest of this reply would fail the same way


PROJECT = Path(__file__).resolve().parent.parent
# Public web pages served next to the webhook. An explicit allow-list: nothing else on disk (like bot/.env) is reachable.
STATIC_FILES = {"index.html", "app.js", "styles.css", "config.js", "panchayat.html", "privacy.html", "data/schemes.js",
                "data/myscheme.js", "data/panchayat/index.json"}
STATIC_PATTERNS = [re.compile(r"data/panchayat/\d{1,9}\.json"), re.compile(r"assets/[\w.-]+\.(png|jpg|jpeg|svg)")]
TYPES = {".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8", ".css": "text/css; charset=utf-8",
         ".json": "application/json; charset=utf-8", ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".svg": "image/svg+xml"}


def static_file(url_path):
    rel = urllib.parse.unquote(url_path).lstrip("/") or "index.html"
    if rel in STATIC_FILES or any(p.fullmatch(rel) for p in STATIC_PATTERNS):
        f = PROJECT / rel
        if f.is_file():
            return f
    return None


_gz_cache = {}


def gzipped(f, body):
    """Compress once per file version, not on every request."""
    key = (f, f.stat().st_mtime_ns)
    if key not in _gz_cache:
        _gz_cache.clear() if len(_gz_cache) > 400 else None
        _gz_cache[key] = gzip.compress(body, 6)
    return _gz_cache[key]


def make_handler(bot):
    class Handler(BaseHTTPRequestHandler):
        def _send(self, code, body=b"", ctype="text/plain"):
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            url = urllib.parse.urlparse(self.path)
            if url.path == "/health":
                return self._send(200, b"ok")
            if url.path == "/webhook":
                q = urllib.parse.parse_qs(url.query)
                ok = (q.get("hub.mode") == ["subscribe"] and config.WA_VERIFY_TOKEN
                      and q.get("hub.verify_token") == [config.WA_VERIFY_TOKEN])
                return self._send(200, q["hub.challenge"][0].encode()) if ok else self._send(403, b"forbidden")
            f = static_file(url.path)
            if f:
                return self._send_file(f)
            self._send(404, b"not found")

        def do_HEAD(self):
            f = static_file(urllib.parse.urlparse(self.path).path)
            if f:
                return self._send_file(f, head=True)
            self._send(404)

        def _send_file(self, f, head=False):
            # phones always recheck (no-cache) but get a tiny 304 when nothing changed, so a redeploy shows up at once
            mtime = int(f.stat().st_mtime)
            since = self.headers.get("If-Modified-Since")
            try:
                fresh = since and email.utils.parsedate_to_datetime(since).timestamp() >= mtime
            except (TypeError, ValueError):
                fresh = False
            if fresh:
                self.send_response(304)
                self.send_header("Cache-Control", "no-cache")
                return self.end_headers()
            body, ctype = f.read_bytes(), TYPES.get(f.suffix, "application/octet-stream")
            zipped = not ctype.startswith("image/") and "gzip" in (self.headers.get("Accept-Encoding") or "")
            if zipped:  # myscheme.js is ~1 MB; gzipped it is a fraction of that on a slow village connection
                body = gzipped(f, body)
            self.send_response(200)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            if zipped:
                self.send_header("Content-Encoding", "gzip")
            self.send_header("Vary", "Accept-Encoding")
            self.send_header("Cache-Control", "no-cache")
            self.send_header("Last-Modified", email.utils.formatdate(mtime, usegmt=True))
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Referrer-Policy", "strict-origin-when-cross-origin")
            self.send_header("X-Frame-Options", "DENY")
            self.end_headers()
            if not head:
                self.wfile.write(body)

        def do_POST(self):
            if urllib.parse.urlparse(self.path).path != "/webhook":
                return self._send(404, b"not found")
            body = self.rfile.read(int(self.headers.get("Content-Length") or 0))
            if config.WA_APP_SECRET:
                if not whatsapp.verify_signature(config.WA_APP_SECRET, body, self.headers.get("X-Hub-Signature-256")):
                    log.warning("rejected webhook with bad signature")
                    return self._send(403, b"bad signature")
            elif bot.client.live:
                log.error("WA_APP_SECRET is not set; refusing webhooks while connected to a real number")
                return self._send(403, b"signature check not configured")
            try:
                payload = json.loads(body)
            except json.JSONDecodeError:
                return self._send(400, b"bad json")
            for msg in whatsapp.parse_webhook(payload):
                bot.submit(msg)
            self._send(200, b"ok")  # answer fast; Meta retries slow webhooks

        def log_message(self, fmt, *args):  # keep request logs out of stderr noise
            log.debug(fmt, *args)

    return Handler


class DualStackServer(ThreadingHTTPServer):
    """Listens on IPv6 and IPv4 at once, so "localhost" works whether a tunnel resolves it to ::1 or 127.0.0.1."""
    address_family = socket.AF_INET6

    def server_bind(self):
        self.socket.setsockopt(socket.IPPROTO_IPV6, socket.IPV6_V6ONLY, 0)
        super().server_bind()


def listen(port, handler):
    try:
        return DualStackServer(("::", port), handler)
    except OSError:  # machine without IPv6
        return ThreadingHTTPServer(("0.0.0.0", port), handler)


def build_bot(db_path=None, client=None):
    intent = None
    if config.INTENT_PROVIDER == "ollama":
        from intent import Intent
        intent = Intent(config.OLLAMA_URL, config.OLLAMA_MODEL)
    return Bot(Engine(data.load(), intent=intent, public_url=config.PUBLIC_URL), Store(db_path or config.DB_PATH),
               client or whatsapp.Client(config.WA_TOKEN, config.WA_PHONE_NUMBER_ID, config.GRAPH_VERSION))


def main():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(levelname)s %(message)s")
    bot = build_bot()
    mode = "LIVE" if bot.client.live else "DRY RUN (no WA_TOKEN / WA_PHONE_NUMBER_ID)"
    log.info("Yojana Sahayak bot on :%d — %s — voice: %s — understanding: %s — %d schemes", config.PORT, mode,
             config.STT_PROVIDER, config.OLLAMA_MODEL if bot.engine.intent else "none", len(bot.engine.d["schemes"]))
    threading.Thread(target=voice.warmup, daemon=True).start()
    listen(config.PORT, make_handler(bot)).serve_forever()


if __name__ == "__main__":
    main()
