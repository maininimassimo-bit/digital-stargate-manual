"""Verify the packaged service fails closed before dispatch without authenticated policy."""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import subprocess
import sys
from tempfile import TemporaryDirectory
from threading import Event


ROOT = Path(__file__).resolve().parent
PACKAGE = runpy.run_path(str(ROOT / "pacchetto.py"))
MANIFEST_PIN = "f38a68e8d63c6757fe14d583376f6f5fc8050c0e40388a31a2213ec5fd522312"
ARCHIVE_PIN = "140caf148acd5d64e22c93a4553e3fd20c34e7eb205ce9cab9238d164e34cae6"
TRUST = "fb77a6a007f3f49f12832c0d36aec1c01fc5c2e852b8373f0cddb59a4b313906"
POLICY = "a" * 64


def refuse(action, reason):
    try:
        action()
    except ValueError as error:
        assert str(error) == reason, str(error)
    else:
        raise AssertionError(reason)


if __name__ == "__main__":
    owner, = sys.argv[1:]
    api = PACKAGE["runtime"]()
    manifest = api["checked"](ROOT / "manifest-runtime.json", MANIFEST_PIN)
    archive = api["checked"](ROOT / "receiver-runtime.zip", ARCHIVE_PIN)
    with TemporaryDirectory(prefix="decam-review-policy-") as work:
        install = api["stage"](Path(work).resolve(), manifest, archive, owner=owner, verify_fixture=lambda _: None)
        entry = runpy.run_path(str(install / api["ENTRY"]))
        observer = entry["load"](entry["TRUST"])
        original = runpy.run_path(str(install / "BKL046-MARS-DECam-Attestazione-V4-20261210/attestazione.py"))
        row = {"user": {"id": original["OWNER_ID"], "type": "User"}, "issue_url": original["ISSUE_URL"],
               "id": 4, "html_url": original["PULL_URL"] + "#issuecomment-4",
               "body": "DSG BKL046 DECAM V4 TRUST " + TRUST + "\nDSG BKL046 DECAM V4 REVIEW POLICY " + POLICY}
        policy = observer["review_policy"]
        assert policy(original, [row]) == POLICY
        assert policy(original, [{**row, "user": {"id": 42, "type": "User"}}]) is None
        refuse(lambda: policy(original, [{**row, "body": row["body"].splitlines()[1]}]),
               "DECAM_REVIEW_POLICY_OWNER_COMMENT")
        conflicting = {**row, "id": 5, "html_url": original["PULL_URL"] + "#issuecomment-5",
                       "body": row["body"].replace(POLICY, "b" * 64)}
        refuse(lambda: policy(original, [row, conflicting]), "DECAM_REVIEW_POLICY_OWNER_CONFLICT")
        observation = observer["live"]()
        assert observation["status"] in ("PENDING_OWNER_ATTESTATION", "ATTESTED")
        for role in ("arb", "rq"):
            command = json.dumps({"schema": "BKL046_DECAM_RECEIPT_REQUEST_R5_V1",
                                  "role": role, "operation": "review"}).encode()
            pin = sha256(command).hexdigest()
            role_root = install / "roles" / role
            (role_root / "inbox" / (pin + ".json")).write_bytes(command)
            (role_root / "approved" / (pin + ".json")).write_text(json.dumps({
                "schema": "BKL046_DECAM_RECEIPT_AUTHORIZATION_R5_V1",
                "role": role, "operation": "review", "requestSha256": pin}))
            def invoke(_raw):
                raise AssertionError("Node signing worker was entered")

            def action():
                entry["workload"](Event(), root=install, role=role, request_pin=pin,
                                  stable=entry["load"](entry["STABLE"])["stable"],
                                  retain=entry["load"](entry["RETAIN"])["retained"],
                                  observe_attestation=lambda: {"status": "ATTESTED", "trustSha256": TRUST,
                                                               "reviewPolicySha256": None}, invoke=invoke)
            refuse(action, "DECAM_REVIEW_GATE_POLICY_UNATTESTED")
            assert not list((role_root / "outbox").iterdir()) and not list((role_root / "consumed").iterdir())
        node = entry["NODE"]
        run = subprocess.run([node, "-e", "require(process.argv[1]); require(process.argv[2]);",
                              install / PACKAGE["WORKER"],
                              install / "BKL046-MARS-DECam-Guardia-Verdetti-R5-20261210/guardia.cjs"],
                             capture_output=True, timeout=5)
        assert run.returncode == 0, run.stderr
    print(json.dumps({"files": 86, "relocatedWorkerLoaded": True, "unknownAndConflictingOwnersTested": True,
                      "arbAndRqRefusedBeforeDispatchWithoutPolicy": True, "liveAttestation": observation["status"],
                      "authenticatedReviewPolicyFound": observation["reviewPolicySha256"] is not None,
                      "actualServiceStarted": False, "admissionRequested": False, "pixInsightStarted": False}, indent=2))
