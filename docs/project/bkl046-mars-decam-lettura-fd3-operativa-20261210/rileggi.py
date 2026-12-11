"""Read the FD3-bound R4 lease from the canonical state without changing it."""

import json
from pathlib import Path
import sys


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))

from barriera import need, unique
from colleziona import collect
from osserva import ROOT, _observe_existing


def sample(state, row):
    need(type(row) is dict and set(row) == {"scope", "ack", "grant", "guardian_pid"},
         "DECAM_FD3_READ_REQUEST")
    scope = row["scope"]
    need(type(scope) is dict and type(scope.get("originalParentPid")) is int,
         "DECAM_FD3_READ_PARENT")
    with _observe_existing(state, **row, parent_pid=scope["originalParentPid"]) as read:
        result = read()
        return {**result["node"], "originalParentFiletime": result["renderer"]["parentFiletime"]}


def execute(state, mode, raw):
    need(0 < len(raw) <= 4096, "DECAM_FD3_READ_SIZE")
    row = json.loads(raw, object_pairs_hook=unique)
    if mode == "collect":
        need(type(row) is dict and set(row) == {"ack", "request", "nonce", "reviewed_ui", "invocations"},
             "DECAM_FD3_COLLECT_REQUEST")
        return collect(state, **row)
    if mode == "sample":
        return sample(state, row)
    raise ValueError("DECAM_FD3_READ_MODE")


if __name__ == "__main__":
    need(len(sys.argv) == 2, "DECAM_FD3_READ_MODE")
    print(json.dumps(execute(ROOT / "state", sys.argv[1], sys.stdin.buffer.read(4097)), sort_keys=True))
