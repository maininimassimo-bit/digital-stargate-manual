"""Verify exact protected staging with a real relocated preflight and test-only keys."""
from base64 import b64decode, b64encode
import json
from pathlib import Path
import runpy
import subprocess
import sys
from tempfile import TemporaryDirectory


ROOT = Path(__file__).resolve().parent
API = runpy.run_path(str(ROOT / "deposita.py"))
PRE = ROOT.parent / "BKL046-MARS-DECam-Preflight-Firmatario-R5-20261210"
INSTALLER = runpy.run_path(str(PRE / "installa.py"))


def refuse(action, reason):
    try:
        action()
    except ValueError as error:
        assert str(error) == reason, str(error)
    else:
        raise AssertionError(reason)


if __name__ == "__main__":
    owner, = sys.argv[1:]
    with TemporaryDirectory(prefix="decam-stage-verdict-") as work:
        installed = INSTALLER["install"](Path(work).resolve(), owner)
        root = Path(installed["activation"]).parent.parent
        activation = API["read_activator"](root)
        node = "C:/Program Files/DSG-MARS-v12-Signer/node.exe"
        trust = root / "BKL046-MARS-DECam-Identita-V4-20261210/trust-candidato.json"
        run = subprocess.run([node, PRE / "fixture.cjs", root, trust, installed["commissioningIndexSha256"]],
                             capture_output=True, timeout=12)
        assert run.returncode == 0, run.stderr
        packet = json.loads(run.stdout)
        payload = {key: packet[key] for key in API["LIMITS"]}
        observation = {"status": "ATTESTED", "reviewPolicySha256": packet["policySha256"]}

        def stage(p, observed=None):
            return API["stage"](root, json.dumps(p).encode(), activation=activation, owner=owner,
                                observe=lambda _: observation if observed is None else observed)

        role = root / "roles/arb"
        pin = packet["requestSha256"]
        inbox = role / "inbox" / (pin + ".json")
        approval = role / "approved" / (pin + ".json")
        refuse(lambda: stage(payload, {"status": "ATTESTED"}), "DECAM_REVIEW_DELIVERY_OWNER_POLICY")
        invalid = json.loads(b64decode(payload["verdict"]))
        invalid["signature"] = b64encode(bytes(64)).decode()
        verdict = json.dumps(invalid).encode()
        forged_approval = json.loads(b64decode(payload["approval"]))
        forged_approval["evidenceSha256"] = API["digest"](verdict)
        forged = {**payload, "verdict": b64encode(verdict).decode(),
                  "approval": b64encode(json.dumps(forged_approval).encode()).decode()}
        refuse(lambda: stage(forged), "DECAM_REVIEW_PREFLIGHT_VERDICT_REFUSED")
        assert not inbox.exists() and not approval.exists() and not (root / "review-policy.json").exists()
        # Reproduce the intermediate durable state of a prior process exit.
        with inbox.open("xb") as writer:
            writer.write(b64decode(payload["request"]))
        assert not approval.exists()
        assert stage(payload)["status"] == "STAGED"
        assert stage(payload)["status"] == "ALREADY_PRESENT"
        assert approval.read_bytes() == b64decode(payload["approval"])
        report = role / "approved" / (pin + ".report.txt")
        original = report.read_bytes()
        report.write_bytes(b"unexpected preexisting bytes")
        refuse(lambda: stage(payload), "DECAM_REVIEW_DELIVERY_COLLISION")
        assert report.read_bytes() == b"unexpected preexisting bytes" and original != report.read_bytes()
        assert not list((role / "outbox").iterdir()) and not list((role / "consumed").iterdir())
    print(json.dumps({"realPreflightAgainstInstalledIndex": True, "wrongPolicyAndForgedVerdictRefused": True,
                      "interruptedPublicationResumedWithoutOverwriting": True, "duplicateIsIdempotent": True,
                      "collisionRefusedWithoutReplacement": True, "actualServiceStarted": False,
                      "admissionRequested": False, "pixInsightStarted": False}, indent=2))
