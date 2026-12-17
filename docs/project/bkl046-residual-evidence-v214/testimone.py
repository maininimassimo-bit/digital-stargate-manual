from pathlib import Path
import json
import msvcrt
import os
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
from native_identity import self_identity

folder, mode = sys.argv[1:]
me = self_identity()
msvcrt.setmode(3,os.O_BINARY)
with os.fdopen(3,"wb",buffering=0) as pipe:
    pipe.write(f"{me['pid']} {me['creationFiletime']}\n".encode("ascii"))
value = json.loads(sys.stdin.buffer.read(4097))
assert value["parentPid"] == me["pid"] and value["parentCreationFiletime"] == me["creationFiletime"]
assert value["operatorPid"] == os.getppid()
if mode == "parent-failed":
    raise SystemExit(37)
if mode != "missing-exit-evidence":
    with (Path(folder)/"exit-fixture.json").open("x",encoding="utf-8") as stream:
        json.dump(dict(reservation=value["reservation"],parentPid=me["pid"],childExitCode=0),stream)
