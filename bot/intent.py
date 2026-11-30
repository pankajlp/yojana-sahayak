"""Understand what a user means when plain parsing fails, using a local Ollama model.

The model never answers the user and never writes facts. It only picks one of the options the bot is showing
(or "none"), plus optional search words, returned as JSON constrained by a schema. If Ollama is off, slow,
or returns something unexpected, every method returns None and the bot behaves as it did without it.
"""
import json
import logging
import time
import urllib.request

log = logging.getLogger("intent")

SYSTEM = """You help a WhatsApp helpline for government schemes in Jharkhand, India.
Users are often poor, may be barely literate, and write or speak in Hindi, Hinglish or English.
Their messages are often voice transcripts with mistakes (wrong spellings, words that sound alike).

Your only job: decide which ONE of the listed options the user most likely means.
- Reply with the option's key exactly as listed, or "none" if no option clearly fits.
- Judge by meaning, not exact words. Example: "बुढ़ापे की पेंशन" means the elderly / pension option.
- Never guess wildly. If unsure, reply "none".
- A message that only describes the user's situation (age, family, where they live, what they have)
  without asking for something an option offers must get "none".
- If the user names a scheme or need that is not in the options, set "search" to 1-4 short keywords
  (Hindi or English) for it; otherwise set "search" to "".
"""


class Intent:
    def __init__(self, url, model, timeout=25):
        self.url = url.rstrip("/") + "/api/chat"
        self.model, self.timeout = model, timeout

    def choose(self, text, options, context=""):
        """options: list of (key, label). Returns (key or None, search words or "")."""
        keys = [k for k, _ in options]
        listing = "\n".join(f"{k}: {label}" for k, label in options)
        prompt = (f"{context}\n\nOptions:\n{listing}\n\nUser message: \"{text}\"\n\n"
                  "Which option key does the user mean? JSON only.")
        schema = {"type": "object", "properties": {"choice": {"type": "string", "enum": keys + ["none"]},
                                                     "search": {"type": "string"}},
                  "required": ["choice", "search"]}
        result = self._ask(prompt, schema)
        if not result:
            return None, ""
        choice = result.get("choice")
        search = (result.get("search") or "").strip()[:60]
        return (choice if choice in keys else None), search

    def yes_no(self, text, question):
        """True / False / None for a free-form answer to a yes/no question."""
        key, _ = self.choose(text, [("yes", "हाँ / yes / agrees / the condition is true for them"),
                                    ("no", "नहीं / no / disagrees / the condition is not true for them")],
                             context=f"The bot asked: \"{question}\"")
        return {"yes": True, "no": False}.get(key)

    def _ask(self, prompt, schema):
        body = {"model": self.model, "stream": False, "format": schema, "keep_alive": "30m",
                "options": {"temperature": 0},
                "messages": [{"role": "system", "content": SYSTEM}, {"role": "user", "content": prompt}]}
        start = time.time()
        try:
            req = urllib.request.Request(self.url, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=self.timeout) as r:
                content = json.loads(r.read())["message"]["content"]
            result = json.loads(content)
            log.info("intent in %.1fs", time.time() - start)
            return result if isinstance(result, dict) else None
        except Exception as e:  # Ollama off, model missing, timeout, bad JSON: fall back silently
            log.warning("intent unavailable (%s)", type(e).__name__)
            return None
