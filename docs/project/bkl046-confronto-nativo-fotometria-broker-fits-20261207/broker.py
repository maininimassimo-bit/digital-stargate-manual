"""Expose held FITS paths to the identified, still-live launcher over its inherited pipes."""
from contextlib import ExitStack
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import sys
from uuid import uuid4

sys.path.insert(0,str(Path(__file__).resolve().parent))
from custodia_fits import stage
from fonte_r4 import ProcessWitness, from_pairs


PIN = "c7d371c17bef7610680c4d699d09b09e9d76bb9450360013f63d9eb4c838e272"
ROLES = {"science":"sciimg","mask":"mskimg"}


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def receive(source):
    raw = source.readline(8193)
    if not raw:
        return None
    require(len(raw) <= 8192 and raw.endswith(b"\n"), "BROKER_MESSAGE_BOUND")
    return json.loads(raw,object_pairs_hook=from_pairs)


def send(record):
    print(json.dumps(record,separators=(",",":"),allow_nan=False),flush=True)


def serve(root, scratch, source, live):
    start = receive(source)
    require(type(start) is dict and set(start) == {"command","reservation","request"} and
            start["command"] == "init" and
            re.fullmatch(r"[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}",start["reservation"]) and
            re.fullmatch(r"[a-f0-9]{32}",start["request"]), "BROKER_INIT")
    reservation, request = start["reservation"], start["request"]
    raw = (root / "BKL046-Confronto-Nativo-Fotometria-Ingressi-20261207/manifest.json").read_bytes()
    require(sha256(raw).hexdigest() == PIN, "BROKER_MANIFEST")
    index = json.loads(raw)
    previous = set()
    live.check()
    send(dict(status="ready"))
    while True:
        job = receive(source)
        if job is None:
            return
        live.check()
        require(type(job) is dict and job.get("reservation") == reservation and job.get("request") == request,
                "BROKER_SCOPE")
        if job.get("command") == "finish":
            require(set(job) == {"command","reservation","request"} and len(previous) == 14,
                    "BROKER_VISITS_INCOMPLETE")
            send(dict(status="finished",visits=len(previous)))
            return
        require(set(job) == {"command","reservation","request","field","visit","pins"}
                and job["command"] == "hold" and job["field"] in ("orion","m20"), "BROKER_COMMAND")
        field, visit = job["field"], job["visit"]
        listed = index[field]["exposures"]
        require(type(visit) is str and visit in listed and (field,visit) not in previous,
                "BROKER_VISIT")
        descriptors = {role:listed[visit][source_role] for role, source_role in ROLES.items()}
        require(job["pins"] == {role:d["fitsSha256"] for role,d in descriptors.items()}, "BROKER_FITS_PIN")
        with ExitStack() as cleanup:
            held = {role:cleanup.enter_context(stage(root,scratch,d)) for role,d in descriptors.items()}
            live.check()
            exchange = uuid4().hex
            send(dict(status="held",exchange=exchange,files={
                role:dict(path=str(obj.path),fitsSha256=obj.fitsSha256) for role,obj in held.items()}))
            while True:
                control = receive(source)
                if control is None:
                    return
                live.check()
                require(type(control) is dict and set(control) == {"command","reservation","request","exchange"}
                        and control["reservation"] == reservation and control["request"] == request
                        and control["exchange"] == exchange and control["command"] in ("validate","release"),
                        "BROKER_EXCHANGE")
                require(all(obj.valid() for obj in held.values()), "BROKER_HANDLE_INVALID")
                if control["command"] == "release":
                    break
                send(dict(status="valid",exchange=exchange))
        live.check()
        previous.add((field,visit))
        send(dict(status="released",exchange=exchange))


if __name__ == "__main__":
    root, scratch = map(Path,sys.argv[1:3])
    caller = int(sys.argv[3])
    require(os.getppid() == caller, "BROKER_PARENT")
    witness = ProcessWitness(caller,int(sys.argv[4]),int(sys.argv[5]))
    try:
        try:
            serve(root,scratch,sys.stdin.buffer,witness)
        except (ValueError,TypeError) as error:
            send(dict(status="failed",reason=str(error)))
            raise SystemExit(9)
    finally:
        witness.close()
