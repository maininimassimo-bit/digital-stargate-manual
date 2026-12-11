"""Use the existing Node enrollment writer and the Python action store on NTFS."""

import json
from pathlib import Path
import runpy
import subprocess
import sys
from tempfile import TemporaryDirectory


ROOT = Path(__file__).resolve().parent
API = runpy.run_path(str(ROOT / "consumo.py"))
OPERATION = API["OPERATION"]
NODE = Path("C:/Program Files/DSG-MARS-v12-Signer/node.exe")
CLAIM = {"operation": OPERATION, "sessionNonce": "1" * 32,
         "enrollmentSha256": "2" * 64, "operatorGrantSha256": "3" * 64, "subjectSha256": "4" * 64}
LEASE = {"operation": OPERATION, "reservation": "00000000-0000-4000-8000-000000000001",
         "session": 2, "originalParentPid": 5432, "originalParentFiletime": "134400010000000001",
         "currentSha256": "5" * 64, "r4ManifestSha256": "6" * 64, "activeSha256": "7" * 64,
         "originalSha256": "8" * 64}


def refuse(attempt, expected):
    try:
        attempt()
    except ValueError as error:
        assert str(error) == expected, str(error)
    else:
        raise AssertionError(expected)


def acquire(enrolled):
    source = ROOT.parent / "BKL046-MARS-DECam-Mandato-Differenziale-20261209/consumo.cjs"
    code = """
const fs=require('node:fs'), crypto=require('node:crypto'), assert=require('node:assert/strict');
const [source,dir,hash]=process.argv.slice(1);
const digest=raw=>crypto.createHash('sha256').update(raw).digest('hex');
assert.equal(digest(fs.readFileSync(source)),hash);
const claim=JSON.parse(fs.readFileSync(0));
const api=require(source);
const values=api.bindClaimStore(dir,api.directoryIdentity(dir)).claim(claim);
const nonce=action=>digest(JSON.stringify({action,operatorGrantSha256:claim.operatorGrantSha256,
    sessionNonce:claim.sessionNonce,subjectSha256:claim.subjectSha256})).slice(0,32);
console.log(JSON.stringify({values,start:nonce('START_NATIVE'),close:nonce('CLOSE_NATURAL')}));
"""
    assert API["digest"](NODE.read_bytes()) == "b29e0c4f4f9ebcd1aabc5824a0ac8993b407733c3531d6f486bcc0f39051c484"
    expected = "5f486fcec61c644089384f4b21b0b1171e6ae9e5ee6da77bb889a203d670241a"
    output = subprocess.run([NODE, "-e", code, source, enrolled, expected], input=API["encode"](CLAIM),
                            timeout=10, check=True, capture_output=True)
    return json.loads(output.stdout)


def store(root, acquired, live):
    a, b = root / "enrolled", root / "actions"
    return API["Consume"](enrolled=a, enrolled_id=API["directory_id"](a), actions=b,
                          actions_id=API["directory_id"](b), claim=CLAIM,
                          acquisition_sha256=acquired["values"]["recordSha256"], read_lease=lambda: dict(live))


def request(nonce):
    return {**CLAIM, "sessionNonce": nonce}


def protected_ingress():
    service = runpy.run_path(str(ROOT / "ingresso.py"))
    lookups = dict.fromkeys(("window", "windowChallenge"), lambda *args: None)
    usage = dict.fromkeys(("enrolled", "enrolled_id", "actions", "actions_id"))
    options = dict(configuration={}, usage=usage, acquisition_sha256="", fd3={}, caller_pid=0, caller_filetime="",
                   image_path_sha256="b" * 64, bridge={}, operator_sid="", scope={},
                   enrollment_nonce="", expires_ms=0, ready=None, confirmed=None)
    refuse(lambda: service["serve"](lookups={**lookups, "claim": lambda: {}}, **options),
           "DECAM_CONSUME_INGRESS_LOOKUPS")
    refuse(lambda: service["serve"](lookups={**lookups, "consume": lambda row: row}, **options),
           "DECAM_CONSUME_INGRESS_LOOKUPS")
    refuse(lambda: service["serve"](lookups=lookups, **options), "DECAM_OPERATOR_TOKEN_SCOPE")


def main(args):
    if args:
        assert Path(args[0]).parent == Path("O:/") and Path(args[0]).name.startswith("decam-action-consume-")
        root = Path(args[0])
        a = json.loads((root / "worker-input.json").read_bytes())
        reader = store(root, a, LEASE)
        assert reader.read_claim() == CLAIM
        print(json.dumps(reader.consume_action(request(a["start"]))))
        return

    with TemporaryDirectory(prefix="decam-action-consume-", dir="O:/") as work:
        root = Path(work)
        (root / "enrolled").mkdir()
        (root / "actions").mkdir()
        acquired = acquire(root / "enrolled")
        assert acquired["start"] == API["action_nonce"](CLAIM, "START_NATIVE")
        assert acquired["close"] == API["action_nonce"](CLAIM, "CLOSE_NATURAL")
        live = dict(LEASE)
        reader = store(root, acquired, live)
        assert reader.read_claim() == CLAIM
        refuse(lambda: reader.consume_action(request(acquired["close"])), "DECAM_CONSUME_REQUEST")
        refuse(reader.read_claim, "DECAM_CONSUME_FENCED")
        reader = store(root, acquired, live)
        live["originalParentFiletime"] = "134400010000000002"
        refuse(reader.read_claim, "DECAM_CONSUME_SCOPE_DRIFT")
        live = dict(LEASE)
        reader = store(root, acquired, live)
        records = [reader.consume_action(request(acquired[label])) for label in ("start", "close")]
        for action, record in zip(API["ACTIONS"], records, strict=True):
            held = (root / "actions" / (record["sessionNonce"] + ".json")).read_bytes()
            assert API["digest"](held) == record["recordSha256"]
            parsed = json.loads(held)
            assert parsed["lease"] == LEASE and parsed["action"] == action
        refuse(lambda: reader.consume_action(request(acquired["close"])), "DECAM_CONSUME_ORDER")
        reader = store(root, acquired, live)
        refuse(lambda: reader.consume_action(request(acquired["start"])), "DECAM_CONSUME_ALREADY_RESERVED")

    with TemporaryDirectory(prefix="decam-action-consume-", dir="O:/") as work:
        root = Path(work)
        (root / "enrolled").mkdir()
        (root / "actions").mkdir()
        acquired = acquire(root / "enrolled")
        nonce_file = root / "actions" / (acquired["start"] + ".json")
        nonce_file.touch(exist_ok=False)
        reader = store(root, acquired, LEASE)
        refuse(lambda: reader.consume_action(request(acquired["start"])), "DECAM_CONSUME_ALREADY_RESERVED")
        assert nonce_file.read_bytes() == b""

    with TemporaryDirectory(prefix="decam-action-consume-", dir="O:/") as work:
        root = Path(work)
        (root / "enrolled").mkdir()
        (root / "actions").mkdir()
        acquired = acquire(root / "enrolled")
        (root / "worker-input.json").write_bytes(API["encode"](acquired))
        command = [sys.executable, "-I", "-S", "-B", __file__, root]
        with subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE) as first, \
                subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE) as second:
            results = []
            for child in (first, second):
                try:
                    out, err = child.communicate(timeout=10)
                except subprocess.TimeoutExpired:
                    child.kill()
                    child.communicate(timeout=5)
                    raise
                results.append((child.returncode, out, err))
        assert sorted(row[0] for row in results) == [0, 1]
        winner = next(row for row in results if row[0] == 0)
        loser = next(row for row in results if row[0] == 1)
        assert json.loads(winner[1])["sessionNonce"] == acquired["start"]
        assert b"DECAM_CONSUME_ALREADY_RESERVED" in loser[2]
        reader = store(root, acquired, LEASE)
        refuse(lambda: reader.consume_action(request(acquired["start"])), "DECAM_CONSUME_ALREADY_RESERVED")
        claim_file = root / "enrolled" / (CLAIM["sessionNonce"] + ".json")
        claim_file.write_bytes(claim_file.read_bytes() + b"\n")
        refuse(lambda: store(root, acquired, LEASE), "DECAM_CONSUME_ACQUISITION_BYTES")

    with TemporaryDirectory(prefix="decam-action-consume-", dir="O:/") as work:
        root = Path(work)
        (root / "enrolled").mkdir()
        (root / "actions").mkdir()
        acquired = acquire(root / "enrolled")
        reader = store(root, acquired, LEASE)
        reader.consume_action(request(acquired["start"]))
        path = root / "actions" / (acquired["start"] + ".json")
        path.write_bytes(path.read_bytes() + b" ")
        refuse(lambda: reader.consume_action(request(acquired["close"])), "DECAM_CONSUME_ACTION_DRIFT")
        assert not (root / "actions" / (acquired["close"] + ".json")).exists()

    protected_ingress()
    print(json.dumps({"actualNodeEnrollment": True, "actualNtfsActionRecords": True,
                      "bothActionRecordsBoundToR4": True, "nonceParityWithNode": True,
                      "outOfOrderRejected": True, "modifiedEnrollmentRejected": True,
                      "parentFiletimeDriftRejected": True, "partialRecordRemainsConsumed": True,
                      "previousActionDriftFencesClose": True, "externalUsageCallbacksRejected": True,
                      "ordinaryTokenRejectedByProtectedIngress": True,
                      "onlyOneConcurrentProcessReservedStart": True,
                      "replayAfterProcessExitRejected": True, "canonicalAdmissionRequested": False,
                      "pixInsightStarted": False}, indent=2))


if __name__ == "__main__":
    main(sys.argv[1:])
