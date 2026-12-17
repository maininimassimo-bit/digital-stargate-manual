"""Mutate only temporary NTFS copies and verify no recovery path can retry."""
import json
import os
from pathlib import Path
from hashlib import sha256
import subprocess
import sys
import tempfile

root = Path(__file__).resolve().parent
worker = root / "recupera.py"
source = worker.read_bytes()
if sha256(source).hexdigest() != "08e2a99bd02fa714674a2213be4d3c40a3c96926c6b942a572d399b7f5e9cd51":
    raise ValueError("Worker pin")
mod = {"__name__": "pinned_recovery"}
exec(compile(source, str(worker), "exec"), mod)
cases = {
    "returned": "RETURN_RECORDED",
    "no-receipt": "OUTCOME_UNKNOWN_RETURN_UNATTESTED",
    "unattested-receipt": "OUTCOME_UNKNOWN_RETURN_UNATTESTED",
    "missing-intent": "OUTCOME_UNKNOWN_INTENT_MISSING",
    "partial-intent": "OUTCOME_UNKNOWN_INTENT_UNTRUSTED",
    "wrong-claim": "OUTCOME_UNKNOWN_INTENT_UNTRUSTED",
    "same-bytes-new-file": "OUTCOME_UNKNOWN_INTENT_UNTRUSTED",
    "hardlinked-intent": "OUTCOME_UNKNOWN_INTENT_UNTRUSTED",
    "missing-sealed-receipt": "OUTCOME_UNKNOWN_RECEIPT_UNTRUSTED",
    "altered-receipt": "OUTCOME_UNKNOWN_RECEIPT_UNTRUSTED",
    "absent-stage": "STAGE_UNTRUSTED",
    "altered-stage": "STAGE_UNTRUSTED",
    "alternate-journal": "DIRECTORY_UNTRUSTED",
}


def require(condition, label):
    if not condition:
        raise AssertionError(label)


def file_id(api, path):
    with api.reader(path) as (handle, _):
        return mod["identifier"](api, handle)


def dir_id(api, path):
    with api.directory(path) as handle:
        return mod["identifier"](api, handle)


def record_pin(api, path):
    return dict(id=file_id(api, path), sha256=mod["digest"](path.read_bytes()))


def inventory(api, parents):
    return {str(p): record_pin(api, p) for parent in parents for p in parent.iterdir() if p.is_file()}


def check(api, temporary, name):
    journal, authority = temporary / "journal", temporary / "authority"
    for folder in (journal, authority):
        folder.mkdir()
    host_lock = temporary / "host.lock"
    host_lock.touch(exist_ok=False)
    pin = dict(reservation="r18-replica-only", pid=7512, birth="134400708000000000", tid=8472,
               lock=file_id(api, host_lock))
    intent = journal / "consumed.json"
    payload = mod["wire"](dict(schema="R18_STAGED_RESUME_CONSUMED_V1", pin=pin))
    intent.write_bytes(payload)
    directories = {p.name: dir_id(api, p) for p in (journal, authority)}
    anchor = authority / "staged.json"
    intent_id = file_id(api, intent)
    anchor.write_bytes(mod["wire"](dict(schema="R18_STAGED_RESUME_ANCHOR_V1", pin=pin,
                                       journalId=directories["journal"], intentId=intent_id)))
    receipt = journal / "resume-returned.json"
    seal = None
    if name != "no-receipt":
        receipt.write_bytes(mod["wire"](dict(schema="R18_RESUME_RETURNED_V1",
                                             intentSha256=mod["digest"](payload), previousSuspendCount=1)))
        if name != "unattested-receipt":
            seal = record_pin(api, receipt)
    trusted = dict(pin=pin, directories=directories, stage=record_pin(api, anchor),
                   intentId=intent_id, returnSeal=seal)
    if name == "missing-intent":
        intent.unlink()
    elif name == "partial-intent":
        intent.write_bytes(payload[:len(payload)//2])
    elif name == "wrong-claim":
        intent.write_bytes(mod["wire"](dict(schema="R18_STAGED_RESUME_CONSUMED_V1", pin=dict(pin, tid=0))))
    elif name == "same-bytes-new-file":
        intent.rename(journal / "prior-consumed.json")
        intent.write_bytes(payload)
        require(file_id(api, intent) != intent_id, "Expected different file identity")
    elif name == "hardlinked-intent":
        os.link(intent, journal / "intent-alias.json")
    elif name == "missing-sealed-receipt":
        receipt.unlink()
    elif name == "altered-receipt":
        receipt.write_bytes(b'{"modified":true}')
    elif name == "absent-stage":
        anchor.unlink()
    elif name == "altered-stage":
        anchor.write_bytes(b'{"modified":true}')
    elif name == "alternate-journal":
        journal.rename(temporary / "prior-journal")
        journal.mkdir()
        (journal / "consumed.json").write_bytes(payload)
    tracked = tuple(p for p in temporary.iterdir() if p.is_dir())
    before = inventory(api, tracked)
    # The controller holds the fixture's original exclusive lock during restart readback.
    held = api.open(host_lock, 0xC0000000, 0, 0)
    try:
        response = subprocess.run([sys.executable, "-I", "-S", "-B", "-c", source.decode("ascii"), str(journal),
                                   str(authority), json.dumps(trusted)], capture_output=True,
                                  check=True, timeout=10)
        value = json.loads(response.stdout)
        require(value == dict(state=cases[name], holdReservation=True,
                              resumeAllowed=False, releaseAllowed=False), name)
        require(inventory(api, tracked) == before, "Fresh recovery changed files")
        try:
            alias = api.open(host_lock, 0xC0000000, 0, 0)
        except OSError as error:
            require(error.winerror == 32, error)
        else:
            api.close_handle(alias)
            raise AssertionError("Lost fixture lock")
    finally:
        api.close_handle(held)
    return dict(case=name, readback=value, evidenceFilesUnchanged=True, fixtureLockHeld=True)


if __name__ == "__main__":
    require(os.environ.get("COMPUTERNAME", "").upper() == "DSG-SHARED", "Wrong host")
    api = mod["file_api"]()
    results = []
    for case in cases:
        with tempfile.TemporaryDirectory(prefix="DSG-custody-", dir=root) as folder:
            scratch = Path(folder).resolve()
            require(scratch.parent == root, "Scratch containment")
            results.append(check(api, scratch, case))
    print(json.dumps(dict(schema="BKL046_R18_RESUME_JOURNAL_TAMPER_REPLICA_V1", cases=results,
                          canonicalRegistryAccesses=0, nativeAdmissionRequested=False, pixInsightStarted=False,
                          trustedInputsSuppliedByFixture=True, productionQualified=False),
                     sort_keys=True, indent=2))
