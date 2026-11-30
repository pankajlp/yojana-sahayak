"""WhatsApp Cloud API: webhook parsing, signature check, sending messages, downloading voice notes."""
import hashlib
import hmac
import json
import logging
import urllib.error
import urllib.request

from net import ssl_ctx

log = logging.getLogger("whatsapp")


def verify_signature(app_secret, body, header):
    """Meta signs each webhook POST with HMAC-SHA256 of the raw body using the app secret."""
    if not header or not header.startswith("sha256="):
        return False
    expected = hmac.new(app_secret.encode(), body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, header[len("sha256="):])


def parse_webhook(payload):
    """Incoming user messages from a webhook payload. Status updates (sent/delivered/read) are ignored."""
    out = []
    for entry in payload.get("entry", []):
        for change in entry.get("changes", []):
            value = change.get("value", {})
            for m in value.get("messages", []):
                msg = {"id": m.get("id"), "from": m.get("from"), "type": m.get("type"), "text": None, "media_id": None, "mime": None}
                if m["type"] == "text":
                    msg["text"] = m["text"]["body"]
                elif m["type"] == "interactive":
                    i = m["interactive"]
                    msg["text"] = (i.get("button_reply") or i.get("list_reply") or {}).get("id")
                elif m["type"] == "button":  # quick-reply on a template message
                    msg["text"] = m["button"].get("payload") or m["button"].get("text")
                elif m["type"] in ("audio", "voice"):
                    a = m.get("audio") or m.get("voice") or {}
                    msg["media_id"], msg["mime"] = a.get("id"), a.get("mime_type", "audio/ogg")
                out.append(msg)
    return out


def to_payload(to, message):
    """Engine message -> Cloud API request body."""
    if message["type"] == "buttons":
        return {"messaging_product": "whatsapp", "to": to, "type": "interactive",
                "interactive": {"type": "button", "body": {"text": message["body"]},
                                "action": {"buttons": [{"type": "reply", "reply": b} for b in message["buttons"]]}}}
    return {"messaging_product": "whatsapp", "to": to, "type": "text", "text": {"body": message["body"], "preview_url": False}}


class Client:
    def __init__(self, token, phone_number_id, version="v26.0"):
        self.token, self.phone_id = token, phone_number_id
        self.base = f"https://graph.facebook.com/{version}"

    @property
    def live(self):
        return bool(self.token and self.phone_id)

    def _request(self, url, data=None, raw=False):
        req = urllib.request.Request(url, data=json.dumps(data).encode() if data is not None else None,
                                     headers={"Authorization": f"Bearer {self.token}", "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=30, context=ssl_ctx()) as r:
                body = r.read()
                return (body, r.headers.get("Content-Type")) if raw else json.loads(body)
        except urllib.error.HTTPError as e:
            try:
                err = json.loads(e.read()).get("error", {})
                reason = f"({err.get('code')}) {err.get('message')}"
            except ValueError:
                reason = "unreadable error body"
            log.error("Meta refused %s: HTTP %s %s", url.split("?")[0].rsplit("/", 1)[-1], e.code, reason)
            raise

    def send(self, to, message):
        payload = to_payload(to, message)
        if not self.live:
            log.info("DRY RUN to %s: %s", to, json.dumps(payload, ensure_ascii=False)[:300])
            return None
        return self._request(f"{self.base}/{self.phone_id}/messages", payload)

    def download_media(self, media_id):
        meta = self._request(f"{self.base}/{media_id}")
        return self._request(meta["url"], raw=True)
