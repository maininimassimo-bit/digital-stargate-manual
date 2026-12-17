import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time

sys.path.insert(0, r"O:\BKL046-R3-QtBench-1f395bc01b0d41ec9f7c4298")
from fonte_r4 import identity, open_record
from vault_dpapi import NODE, NODE_PIN, utc_ms

env = {name: os.environ[name] for name in ("SystemRoot", "WINDIR") if name in os.environ}
expected = identity(NODE)
rows = []
for _ in range(12):
    start = time.monotonic_ns()
    low = utc_ms()
    with open_record(NODE) as held:
        assert hashlib.file_digest(held, "sha256").hexdigest() == NODE_PIN
        assert identity(NODE) == expected
        split = time.monotonic_ns()
        process = subprocess.run([str(NODE), "-e", "process.stdout.write(String(Date.now()))"],
                                 env=env, capture_output=True, check=True, timeout=3,
                                 creationflags=subprocess.CREATE_NO_WINDOW)
        assert not process.stderr
        high = utc_ms()
        assert identity(NODE) == expected
    end = time.monotonic_ns()
    sampled = int(process.stdout)
    rows.append(dict(hashAndIdentityMs=(split-start)/1_000_000, launchAndIdentityMs=(end-split)/1_000_000,
                     bracketMs=high-low, withinPythonBracket=low<=sampled<=high))
result = dict(scope="ordinary-token system image read and clock startup", sample=rows,
              nodeBytes=NODE.stat().st_size, vaultOpened=False)
with Path(sys.argv[1]).open("x", encoding="utf-8") as handle:
    json.dump(result, handle, sort_keys=True, indent=2)
for key in ("hashAndIdentityMs","launchAndIdentityMs"):
    print(key, round(min(row[key] for row in rows),2), round(max(row[key] for row in rows),2))
print("WithinPythonBracket", sum(row["withinPythonBracket"] for row in rows), "of", len(rows))