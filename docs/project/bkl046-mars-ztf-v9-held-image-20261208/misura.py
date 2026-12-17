import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time

sys.path.insert(0, r"O:\BKL046-R3-QtBench-1f395bc01b0d41ec9f7c4298")
from fonte_r4 import identity, open_record, record_identity

root = Path(sys.argv[1])
target = root / "payload.bin"
candidate = root / "replacement.bin"
target.write_bytes(b"fixture original")
candidate.write_bytes(b"fixture replacement")
mode = "import json,os,sys; from pathlib import Path\n"
mode += """try:
 if sys.argv[1] == "write":
  with Path(sys.argv[2]).open("r+b"): pass
 else:
  os.replace(sys.argv[3], sys.argv[2])
except OSError as error:
 print(json.dumps({"winerror":error.winerror,"errno":error.errno}))
else:
 print(json.dumps({"winerror":0,"errno":0}))
"""
def probe(op):
    result = subprocess.run([sys.executable,"-I","-S","-B","-c",mode,op,str(target),str(candidate)],
                           capture_output=True, check=True, timeout=10)
    return json.loads(result.stdout)

assert probe("write")["errno"] == 0
with open_record(target) as held:
    initial = identity(target)
    assert record_identity(os.fstat(held.fileno())) == initial
    pin = hashlib.file_digest(held, "sha256").hexdigest()
    blocked = {name:probe(name) for name in ("write","replace")}
    assert blocked["write"]["errno"] == 13 and blocked["replace"]["winerror"] in (5,32), blocked
    assert identity(target) == record_identity(os.fstat(held.fileno())) == initial
    held.seek(0)
    assert hashlib.file_digest(held,"sha256").hexdigest() == pin
assert probe("replace")["errno"] == 0 and target.read_bytes() == b"fixture replacement"
result = dict(open_record_sha256=hashlib.sha256(Path(sys.modules["fonte_r4"].__file__).read_bytes()).hexdigest(),
              distinctChildEvidence=blocked, replacementAfterClose=True, fixtureOnly=True, vaultOpened=False)
with (root/"riscontro.json").open("x", encoding="utf-8") as file:
    json.dump(result,file,sort_keys=True)
print(json.dumps(result))