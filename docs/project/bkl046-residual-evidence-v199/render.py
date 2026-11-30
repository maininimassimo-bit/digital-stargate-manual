"""Render the Phase A candidate without launching or reserving anything."""
from hashlib import sha256
import json
from pathlib import Path
import re

ORDER = ("capture", "runtime", "client", "smoke", "publisher", "host")


def render(root, nonce, descriptor, sources):
    if re.fullmatch(r"O:/BKL046-Drizzle-pipe-smoke-[A-Za-z0-9-]+", root) is None:
        raise ValueError("invalid private path")
    if any(re.fullmatch(r"[a-f0-9]{64}", pin) is None for pin in (nonce, descriptor)):
        raise ValueError("invalid launch pin")
    if set(sources) != set(ORDER):
        raise ValueError("source set differs")
    lines = ["#engine v8-private"]
    for name in ORDER:
        path, pin = sources[name]
        raw = Path(path).read_bytes()
        if sha256(raw).hexdigest() != pin:
            raise ValueError("changed source: " + name)
        lines.append(raw.decode("utf-8").replace("\r\n", "\n"))
    args = ", ".join(json.dumps(value) for value in (root, nonce, descriptor))
    lines.append("runFrozenDrizzleLayout(" + args + ");")
    raw = ("\n".join(lines) + "\n").encode()
    if len(raw) > 65536:
        raise ValueError("PJSR candidate exceeds source limit")
    return raw
