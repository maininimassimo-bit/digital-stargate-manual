"""Sample the canonical R4 lease and recorded acquisition for the deployment signer."""
from base64 import b64decode
from hashlib import sha256
import json
from pathlib import Path
import sys


HERE = Path(__file__).resolve().parent
DEPENDENCIES = {
    "role": ("BKL046-MARS-DECam-Custodia-Deployment-R5-20261210/verifica-ruolo.py",
             "97632024c04af9074b897b224795992c9ac70720406f771711bc47a504d3c7c6"),
    "lease": ("BKL046-MARS-DECam-Lettore-Prova-Grafica-V4-20261210/lettore.py",
              "6149263963a380e97a54efb6ad2b4d5725601b5ac28c3b7b3559e0e22ab5921e"),
    "claim": ("BKL046-MARS-DECam-Consumo-Operativo-V4-20261210/consumo.py",
              "3beb6fccc9180cb291167e8dd03b3e45615695c80eb5123cec535b63fa630c11"),
}
FIELDS = {"scope", "fd3", "callerPid", "callerFiletime", "bridge", "observer",
          "operatorSid", "usage", "acquisitionSha256"}


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def component(name):
    relative, pin = DEPENDENCIES[name]
    source = HERE.parent / relative
    raw = source.read_bytes()
    need(sha256(raw).hexdigest() == pin, "DECAM_DEPLOYMENT_READER_DEPENDENCY")
    namespace = {"__name__": "pinned_deployment_reader", "__file__": str(source)}
    exec(compile(raw, str(source), "exec"), namespace)
    return namespace


def unique(pairs):
    row = dict(pairs)
    need(len(row) == len(pairs), "DECAM_DEPLOYMENT_READER_DUPLICATE")
    return row


def decode(raw):
    return json.loads(raw.decode("utf-8", errors="strict"), object_pairs_hook=unique)


def read_acquisition(read_lease, handoff, claim, api):
    usage = handoff["usage"]
    need(type(usage) is dict and set(usage) == {"enrolled", "enrolled_id", "actions", "actions_id"}
         and all(type(usage[key]) is str for key in ("enrolled", "actions"))
         and all(type(usage[key]) is list and len(usage[key]) == 3
                 and all(type(number) is int and 0 <= number < 2**64 for number in usage[key])
                 for key in ("enrolled_id", "actions_id")), "DECAM_DEPLOYMENT_READER_USAGE")
    acquisition = handoff["acquisitionSha256"]
    records = api["Consume"](**usage, claim=claim, acquisition_sha256=acquisition, read_lease=read_lease)
    need(records.read_claim() == claim, "DECAM_DEPLOYMENT_READER_ACQUISITION")
    return {"lease": read_lease(), "acquisitionIdentity": list(map(str, records.initial_read)), "acquisition": {
        "action": "ACQUIRE", "sessionNonce": claim["sessionNonce"], "claimSha256": acquisition,
    }}


def observe_handoff(handoff, claim, bind_lease, api):
    need(type(handoff) is dict and set(handoff) == FIELDS and type(handoff["scope"]) is dict,
         "DECAM_DEPLOYMENT_READER_HANDOFF")
    with bind_lease(scope=handoff["scope"], fd3=handoff["fd3"], caller_pid=handoff["callerPid"],
                    caller_filetime=handoff["callerFiletime"]) as read:
        return read_acquisition(read, handoff, claim, api)


def production(raw):
    request = decode(raw)
    need(type(request) is dict and set(request) == {"servicePid", "imagePathSha256", "handoff", "claim"},
         "DECAM_DEPLOYMENT_READER_REQUEST")
    role = component("role")
    role["main"](request["servicePid"], request["imagePathSha256"])
    handoff_raw = b64decode(request["handoff"], validate=True)
    need(0 < len(handoff_raw) <= 32768 and type(request["claim"]) is dict,
         "DECAM_DEPLOYMENT_READER_REQUEST")
    result = observe_handoff(decode(handoff_raw), request["claim"], component("lease")["canonical_lease"],
                             component("claim"))
    role["main"](request["servicePid"], request["imagePathSha256"])
    return result


if __name__ == "__main__":
    try:
        raw = sys.stdin.buffer.read(49153)
        need(0 < len(raw) <= 49152, "DECAM_DEPLOYMENT_READER_INPUT")
        print(json.dumps(production(raw), sort_keys=True))
    except (ValueError, OSError, RuntimeError, TypeError, KeyError) as error:
        label = str(error)
        print(label if label.startswith("DECAM_") else "DECAM_DEPLOYMENT_READER_FAILED", file=sys.stderr)
        raise SystemExit(13)