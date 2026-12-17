"""Witness process for an isolated job-bound API probe bootstrap."""
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import sys
import time

root=Path.cwd()
assert root.drive=="O:" and root.parent.name=="native-api-probe-operations"
assert root.parent.parent.name.startswith("DSG-integrated-")
entry=Path(sys.argv[1])
assert entry==root/"entry.js"
permit=root/"native-effects-permit.bin"
value=permit.read_bytes()
assert len(value)==32
config=re.search(rb'"leaf":"native-effects-permit\.bin","deadline":[0-9]+,"wait":30,"sha256":"([0-9a-f]{64})"',entry.read_bytes())
assert config and sha256(value).hexdigest().encode("ascii")==config[1]
with (root/"witness-ready.json").open("x",encoding="ascii") as f:
    json.dump(dict(pid=os.getpid(),permitSha256=config[1].decode("ascii")),f)
deadline=time.monotonic()+80
while not (root/"stop-witness").is_file():
    if time.monotonic()>=deadline:
        raise TimeoutError("Witness completion not requested")
    time.sleep(.025)
