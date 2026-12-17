"""Run one bounded CPU load process and record its actual CPU time."""
from hashlib import sha256
import json
from pathlib import Path
import sys
import time

folder = Path(sys.argv[1])
worker = sys.argv[2]
assert worker in {"1", "2"} and folder.is_dir()
stream = folder / f"worker-{worker}.jsonl"
stopped = folder / "stop"
deadline = time.monotonic_ns() + 300_000_000_000
data = bytes(range(256)) * 256
with stream.open("x", encoding="utf-8", buffering=1) as log:
    sample_after = 0
    while True:
        now = time.monotonic_ns()
        if now >= sample_after:
            done = stopped.exists() or now >= deadline
            log.write(json.dumps(dict(utcNs=time.time_ns(), monoNs=now,
                                      cpuNs=time.process_time_ns(), final=done)) + "\n")
            if done:
                break
            sample_after = now + 250_000_000
        for _ in range(128):
            sha256(data).digest()