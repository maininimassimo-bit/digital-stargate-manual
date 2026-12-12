"""Confirm the unchanged native custody reader can consume complete replica receipts."""
from hashlib import sha256
from pathlib import Path
import json
import re
import runpy
import sys

lab,source,output=map(Path,sys.argv[1:])
if (lab.parent!=Path("O:/") or not re.fullmatch("BKL046-MARS-v12-intent-experiment-[0-9a-f]{12}",lab.name)
        or lab.resolve(strict=True)!=lab):
    raise ValueError("Isolated lab path required")
pin="f9d17462e6ed31c52886a9dac7415b2f4a1fd1eac551a3f80b966cbdd6d85664"
if sha256(source.read_bytes()).hexdigest()!=pin:
    raise ValueError("Custody reader differs")
reader=runpy.run_path(str(source))
consumed=[]
for name in ("normal","before-attempt","after-exit","concurrent"):
    root=lab/name
    with reader["hold"](root) as (identity,pair):
        attempt,exit_=(json.loads(pair[k]) for k in ("attempt.json","same-handle-exit.json"))
        if exit_["attemptSha256"]!=sha256(pair["attempt.json"]).hexdigest() or exit_["exitCode"]!=0:
            raise ValueError("Receipt does not bind the exact attempt")
        if not (exit_["window"]==attempt["window"] and exit_["subjectSha256"]==attempt["subjectSha256"]
                and exit_["sameProcessHandle"] and exit_["closeRequests"]==1):
            raise ValueError("Exit witness identity does not match")
        if identity["files"]["attempt.json"]["fileId"]==identity["files"]["same-handle-exit.json"]["fileId"]:
            raise ValueError("Receipt aliases attempt")
        consumed.append(name)
refused=[]
for name in ("after-attempt","after-close","second-guard-fails","expire-after-attempt","nonzero-exit"):
    try:
        with reader["hold"](lab/name):
            raise ValueError("Uncertain close passed custody")
    except FileNotFoundError as e:
        if e.winerror!=2:
            raise
        refused.append(name)
with output.open("x",encoding="utf-8",newline="\n") as f:
    print(json.dumps(dict(schema="BKL046_MARS_V12_REPLICA_RECEIPT_CUSTODY_READBACK_V1",
                          custodyReaderSha256=pin,completePairsConsumed=consumed,
                          incompletePairsRefused=refused,canonicalRegistryWritten=False),
                     indent=2,sort_keys=True),file=f)