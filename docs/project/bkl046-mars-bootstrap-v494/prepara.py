"""Produce the exact boot-bound replacements for the pinned v427 bootstrap."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from uuid import UUID
from zipfile import ZipFile

BASE_PIN = "3af573d7dd414c1d60cf143bec4c857b0403ebf46c91b662973f018153f6fb6c"
PROBE_PIN = "32ad76b344d1375a7c484c13671e156bc58a7c2f3915eef7bbb746de6709250d"
TERMINAL_PIN = "61d9d47a0e53e1f09abee864e726db33e0ad2781f17bf61cf6c63d7436174e7a"
RESERVATION = "4cbfc473-7bd6-4314-a58c-92728127a9e8"
WORKER = "worker-config.json"
SERVICE = "service/service-config.json"
ATTEMPT = UUID("bdb77fdc-16f3-4fe9-8136-f290772768da").hex


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def digest(raw):
    return sha256(raw).hexdigest()


def encode(row):
    return (json.dumps(row, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()


def prepare(source, probe_raw):
    need(digest(probe_raw) == PROBE_PIN, "BOOTSTRAP_PROBE_PIN")
    probe = json.loads(probe_raw)
    need(
        probe["bootId"] == 24 and probe["host"] == "DSG-SHARED" and probe["scmExitCode"] == 0
        and probe["terminalSha256"] == TERMINAL_PIN and probe["processSession"] == 0
        and probe["dpapiVerified"] is True and probe["allR4WritesDenied"] is True
        and probe["canonicallyAdmitted"] is False and probe["pixInsightStarted"] is False,
        "BOOTSTRAP_PROBE",
    )
    need(digest(source) == BASE_PIN, "BOOTSTRAP_PACKAGE_PIN")
    from io import BytesIO
    with ZipFile(BytesIO(source)) as package:
        members = package.namelist()
        manifest = json.loads(package.read("manifest-candidato.json"))
        need(manifest["schema"] == "BKL046_MARS_PJSR_BOOTSTRAP_REVIEW_PACKAGE_V2"
             and manifest["startDuringDeployment"] is False, "BOOTSTRAP_MANIFEST")
        files = {f["path"]: f for f in manifest["files"]}
        need(len(files) == len(manifest["files"])
             and len(members) == len(set(members))
             and set(members) == {"manifest-candidato.json"} | {"payload/" + name for name in files},
             "BOOTSTRAP_INVENTORY")
        for name, row in files.items():
            raw = package.read("payload/" + name)
            need(len(raw) == row["bytes"] and digest(raw) == row["sha256"], "BOOTSTRAP_SOURCE_FILE")
        worker = json.loads(package.read("payload/" + WORKER))
        service = json.loads(package.read("payload/" + SERVICE))
    need(worker["schema"] == "BKL046_MARS_PJSR_BOOTSTRAP_POLICY_V3" and worker["bootId"] == 23
         and worker["reservation"] == RESERVATION and worker["attempt"] not in (ATTEMPT, UUID(probe["attempt"]).hex)
         and worker["serviceSid"] == service["serviceSid"] == manifest["serviceSid"]
         and service["workerPolicySha256"] == files[WORKER]["sha256"]
         and manifest["configurationSha256"] == files[SERVICE]["sha256"], "BOOTSTRAP_BASE_SCOPE")
    binding = {
        "schema": "BKL046_MARS_BOOTSTRAP_ATTEMPT_V4", "host": "DSG-SHARED", "bootId": 24,
        "attempt": ATTEMPT, "reservation": RESERVATION, "commissioningAttempt": probe["attempt"],
        "commissioningSummarySha256": PROBE_PIN, "commissioningTerminalSha256": TERMINAL_PIN,
        "commissioningResultSha256": probe["resultSha256"], "baseZipSha256": BASE_PIN,
        "r4Retained": {name: worker[name] for name in (
            "registryDirectoryIdentity", "activeSha256", "acquiredSha256", "originalSha256")},
        "startDuringDeployment": False, "nativeAdmission": False, "pixInsight": False,
    }
    replacements = {WORKER: encode({**worker, "bootId": 24, "attempt": ATTEMPT})}
    replacements[SERVICE] = encode({**service, "workerPolicySha256": digest(replacements[WORKER])})
    binding_raw = encode(binding)
    for name, raw in replacements.items():
        files[name].update(bytes=len(raw), sha256=digest(raw))
    result = encode({**manifest, "configurationSha256": digest(replacements[SERVICE]),
                     "attemptRecordSha256": digest(binding_raw)})
    return {"worker-config.json": replacements[WORKER], "service-config.json": replacements[SERVICE],
            "manifest-candidato.json": result, "tentativo.json": binding_raw}


if __name__ == "__main__":
    source, probe, out = (Path(arg) for arg in sys.argv[1:])
    new = prepare(source.read_bytes(), probe.read_bytes())
    for name, raw in new.items():
        with (out / name).open("xb") as file:
            file.write(raw)
    print(json.dumps({name: digest(raw) for name, raw in new.items()}, sort_keys=True))