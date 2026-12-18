"""Publish only the session fields read by the home snapshot."""
import json
from pathlib import Path

FIELDS = (
    "sessionId", "target", "lightStarted", "lightCompleted",
    "integrationHours", "rmsTotalArcsec", "severity",
)


def on_post_build(*, config):
    data = Path(config.site_dir) / "data"
    source = (data / "scientific-session-catalog.json").read_text(encoding="utf-8-sig")
    sessions = json.loads(source)["sessions"]
    if not isinstance(sessions, list) or not all(isinstance(s, dict) for s in sessions):
        raise ValueError("Invalid session catalog")
    ids = [s["sessionId"] for s in sessions]
    if not all(isinstance(key, str) and key.strip() for key in ids) or len(set(ids)) != len(ids):
        raise ValueError("Missing or duplicate session identifier")
    # Keep null, zero and absent measurements distinct. No new scientific values.
    rows = [{key: s[key] for key in FIELDS if key in s} for s in sessions]
    payload = json.dumps({"sessions": rows}, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
    (data / "home-session-summary.json").write_bytes(payload.encode("utf-8"))
