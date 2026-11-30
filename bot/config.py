"""Settings from environment variables, optionally loaded from bot/.env (see .env.example)."""
import os
from pathlib import Path

HERE = Path(__file__).resolve().parent


def _load_env_file(path):
    if not path.exists():
        return
    for line in path.read_text().splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


_load_env_file(HERE / ".env")


def get(key, default=""):
    return os.environ.get(key, default)


WA_TOKEN = get("WA_TOKEN")                      # permanent System User token (or 24h test token)
WA_PHONE_NUMBER_ID = get("WA_PHONE_NUMBER_ID")  # from WhatsApp > API Setup
WA_VERIFY_TOKEN = get("WA_VERIFY_TOKEN")        # any secret string; same value goes in the Meta webhook form
WA_APP_SECRET = get("WA_APP_SECRET")            # App settings > Basic > App secret (for signature checks)
GRAPH_VERSION = get("GRAPH_VERSION", "v26.0")
PORT = int(get("PORT", "8080"))
DB_PATH = get("DB_PATH", str(HERE / "bot.db"))

STT_PROVIDER = get("STT_PROVIDER", "none")      # none | mlx | openai | local
STT_API_BASE = get("STT_API_BASE", "https://api.openai.com/v1")
STT_API_KEY = get("STT_API_KEY")
STT_MODEL = get("STT_MODEL", "whisper-1")
STT_LOCAL_MODEL = get("STT_LOCAL_MODEL", "small")
STT_MLX_MODEL = get("STT_MLX_MODEL", "mlx-community/whisper-large-v3-turbo")

INTENT_PROVIDER = get("INTENT_PROVIDER", "none")  # none | ollama
OLLAMA_URL = get("OLLAMA_URL", "http://127.0.0.1:11434")
OLLAMA_MODEL = get("OLLAMA_MODEL", "qwen3-coder-32k:latest")  # shares the model Hey Buddy already keeps loaded

# Public address of this server, used for "full accounts" links (Tailscale Funnel URL). Empty = no links.
PUBLIC_URL = get("PUBLIC_URL", "")
