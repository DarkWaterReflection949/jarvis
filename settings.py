"""Your own choices, kept in settings.json so they stay out of the copy you share."""
import json
from pathlib import Path

FILE = Path(__file__).resolve().parent / "settings.json"
DEFAULTS = {
    "name": "boss",                                  # what he calls you
    "browser": "",                                   # "brave", "chrome", "edge"... or empty for the Windows default
    "model": "sonnet",                               # "haiku" is quicker, "opus" is smarter and uses more of your plan
    "languages": ["en", "hi", "ml", "ta", "te", "kn", "gu", "mr"],   # fewer languages means fewer mix-ups
}
try:
    CHOSEN = DEFAULTS | json.loads(FILE.read_text(encoding="utf-8-sig"))
except FileNotFoundError:
    CHOSEN = dict(DEFAULTS)
except ValueError:
    raise SystemExit("settings.json has a typing mistake in it. Fix it, or delete it to start fresh.")
