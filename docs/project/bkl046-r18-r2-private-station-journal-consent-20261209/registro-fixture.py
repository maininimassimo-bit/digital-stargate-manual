"""Run the pinned RQ journal reader in the same child that attests its private station."""
import base64
from contextlib import ExitStack
from hashlib import sha256
import json
import os
from pathlib import Path
import tempfile

WORKER = Path("O:/BKL046-R18-R2-Custodia-Registro-Consumo-20261209/collauda.py")
WORKER_SHA = "3aeee569c0f38ca86701578f2db08d8b3dfb72c6144f79569348d9746274399b"

TAIL = r"""
import base64
from hashlib import sha256

raw = base64.b64decode(SOURCE, validate=True)
if sha256(raw).hexdigest() != WORKER_SHA_DECLARED:
    raise ValueError("Wrong pinned journal source")
from pathlib import Path

fixture_root = Path(JOURNAL).parent
if (fixture_root != Path.cwd() or fixture_root.drive.casefold() != "c:"
        or not Path(JOURNAL).name.startswith("rq-rollback-log-")):
    raise ValueError("Isolated worker root differs from the private scratch directory")
original_local = os.environ.get("LOCALAPPDATA")
os.environ["LOCALAPPDATA"] = str(fixture_root)
try:
    worker_scope = dict(__file__=WORKER_LABEL, __name__="station_journal_read_fixture")
    exec(compile(raw, WORKER_LABEL, "exec"), worker_scope)
    if worker_scope["api"]["ANCHOR_PARENT"] != fixture_root:
        raise ValueError("Worker scratch root mismatch")
    try:
        result = worker_scope["worker"]("read", worker_scope["Path"](JOURNAL), ROLE)
    except PermissionError as error:
        result = dict(allowed=False, errno=error.errno, winerror=error.winerror)
    else:
        result = dict(allowed=True, packet=result)
finally:
    if original_local is None:
        os.environ.pop("LOCALAPPDATA", None)
    else:
        os.environ["LOCALAPPDATA"] = original_local
print(json.dumps(dict(stage="journal", pid=os.getpid(), challenge=CHALLENGE, result=result), sort_keys=True), flush=True)
raise SystemExit(37)
"""

def capture_worker():
    raw = WORKER.read_bytes()
    if sha256(raw).hexdigest() != WORKER_SHA:
        raise ValueError("Unexpected journal reader SHA-256")
    compile(raw, str(WORKER), "exec")
    return base64.b64encode(raw).decode("ascii")


def expression(helper, challenge, source, role, folder):
    head, sep, after = helper["PAYLOAD"].rpartition("raise SystemExit(37)")
    if not sep or after.strip():
        raise ValueError("Unexpected witness endpoint")
    constants = dict(CHALLENGE=challenge, SOURCE=source, WORKER_SHA_DECLARED=WORKER_SHA,
                     WORKER_LABEL=str(WORKER), JOURNAL=str(folder), ROLE=role)
    return "\n".join(f"{key} = {value!r}" for key, value in constants.items()) + "\n" + head + TAIL


def verify_outcome(helper, outcome, challenge, session, station, expected):
    result = dict(outcome)
    pid = result.pop("childPid")
    records = [json.loads(line) for line in result.pop("marker").splitlines()]
    if result["exitCode"] != 37 or not result["restrictedListVerified"] or len(records) != 4:
        code = result["exitCode"]
        raise ValueError(f"Unverified journal witness: exit {code}, frames {len(records)}")
    early, identity, dlls, journal = records
    if early != dict(stage="interpreter", pid=pid, challenge=challenge):
        raise ValueError("Wrong interpreter attestation")
    if not helper["verify_identity"](identity, challenge, pid, session, station, "Fixture"):
        raise ValueError("Wrong private station attestation")
    if dlls != dict(stage="nativeLibraries", pid=pid, challenge=challenge,
                    results={"gdi32.dll":0, "ole32.dll":0}):
        raise ValueError("Wrong native library attestation")
    if set(journal) != {"stage", "pid", "challenge", "result"} or (
            journal["stage"], journal["pid"], journal["challenge"]) != ("journal", pid, challenge):
        raise ValueError("Wrong journal witness identity")
    actual = journal["result"]
    observed_allowed = actual.get("allowed") if isinstance(actual, dict) else None
    comparison = dict(matched=False, observedAllowed=None, wellFormed=False)
    if type(observed_allowed) is not bool:
        return comparison
    comparison["observedAllowed"] = observed_allowed
    if observed_allowed:
        packet = actual.get("packet")
        if (set(actual) != {"allowed", "packet"} or not isinstance(packet, dict)
                or set(packet) != {"bytes", "volume", "inode"}
                or any(not isinstance(value, str) for value in packet.values())):
            return comparison
        comparison["wellFormed"] = True
        if expected["allowed"]:
            comparison["fieldsMatched"] = {field: packet[field] == expected["packet"][field]
                                           for field in ("bytes", "volume", "inode")}
    elif (set(actual) == {"allowed", "errno", "winerror"}
          and type(actual["errno"]) is int
          and (actual["winerror"] is None or type(actual["winerror"]) is int)):
        comparison.update(wellFormed=True, errno=actual["errno"], winerror=actual["winerror"])
    comparison["matched"] = comparison["wellFormed"] and actual == expected
    return comparison


def prove(helper, launch, scope, token, sids, runtime, work, api, owner, role, spare, session, station, nonce):
    source = capture_worker()
    data = b"BKL046 R18 synthetic journal for read-only qualification\n"
    root = work.resolve(strict=True)
    if root.drive.casefold() != "c:" or not root.is_dir():
        raise ValueError("Unexpected local fixture root")
    report = []
    with ExitStack() as stack:
        for index, granted in enumerate((True, False)):
            folder = Path(stack.enter_context(tempfile.TemporaryDirectory(
                prefix="rq-rollback-log-", dir=root))).resolve(strict=True)
            journal = folder / "journal.log"
            with journal.open("xb") as stream:
                stream.write(data)
            api["protect"](folder, owner, role, spare, (0x1200A9, 0x1200A9))
            if granted:
                api["protect"](journal, owner, role, spare, (0x1200A9, 0x1200A9))
                stat = journal.stat()
                expected = dict(allowed=True, packet=dict(bytes=base64.b64encode(data).decode("ascii"),
                                      volume=str(stat.st_dev), inode=str(stat.st_ino)))
            else:
                api["protect"](journal, owner, spare, "S-1-5-7", (0x1200A9, 0x1200A9))
                expected = dict(allowed=False, errno=13, winerror=None)
            challenge = f"{nonce}-journal-{index}"
            body = expression(helper, challenge, source, role, folder)
            outcome = launch(scope, token, sids, runtime / "python.exe", body, work,
                             work / f"journal-{index}", station + "\\Fixture")
            comparison = verify_outcome(helper, outcome, challenge, session, station, expected)
            if journal.read_bytes() != data:
                raise ValueError("Fixture journal changed")
            report.append(dict(granted=granted, expectedRead=granted, journalUnchanged=True,
                               sameChildPrivateDesktop=True, readback=comparison))
    return dict(workerSha256=WORKER_SHA, cases=report, passed=all(row["readback"]["matched"] for row in report))