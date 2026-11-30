"""Per-user conversation state in SQLite (one row per WhatsApp number)."""
import json
import sqlite3
import threading
import time

IDLE_RESET = 24 * 3600  # after a day of silence, start from the main menu again (language and profile are kept)
RETENTION = 365 * 86400  # delete everything about a number after 12 months without messages (stated in privacy.html)
SEEN_RETENTION = 7 * 86400


class Store:
    def __init__(self, path):
        self.db = sqlite3.connect(path, check_same_thread=False)
        self.lock = threading.Lock()
        with self.lock:
            self.db.execute("CREATE TABLE IF NOT EXISTS sessions (wa_id TEXT PRIMARY KEY, data TEXT, updated INTEGER)")
            self.db.execute("CREATE TABLE IF NOT EXISTS seen (msg_id TEXT PRIMARY KEY, ts INTEGER)")
            self.db.commit()

    def get(self, wa_id):
        with self.lock:
            row = self.db.execute("SELECT data, updated FROM sessions WHERE wa_id = ?", (wa_id,)).fetchone()
        if not row:
            return {}
        sess = json.loads(row[0])
        if time.time() - row[1] > IDLE_RESET:
            sess = {k: sess[k] for k in ("lang", "profile", "eligible") if k in sess}
        return sess

    def save(self, wa_id, sess):
        with self.lock:
            self.db.execute("INSERT OR REPLACE INTO sessions VALUES (?, ?, ?)",
                            (wa_id, json.dumps(sess, ensure_ascii=False), int(time.time())))
            self.db.commit()

    def close(self):
        with self.lock:
            self.db.close()

    def first_time(self, msg_id):
        """True the first time a message id is seen. WhatsApp re-delivers webhooks that were slow to answer."""
        with self.lock:
            try:
                self.db.execute("INSERT INTO seen VALUES (?, ?)", (msg_id, int(time.time())))
                now = int(time.time())
                self.db.execute("DELETE FROM seen WHERE ts < ?", (now - SEEN_RETENTION,))
                self.db.execute("DELETE FROM sessions WHERE updated < ?", (now - RETENTION,))
                self.db.commit()
                return True
            except sqlite3.IntegrityError:
                return False
