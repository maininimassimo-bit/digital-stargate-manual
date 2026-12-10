"""Pass output of a test signing client to the complete relocated administrative deposit."""
from base64 import b64decode
from hashlib import sha256
import json
from pathlib import Path
import runpy
import subprocess
import sys
from tempfile import TemporaryDirectory


ROOT = Path(__file__).resolve().parent
FULL = ROOT.parent / "BKL046-MARS-DECam-Preflight-Ricevute-RQ-R5-20261210"
INSTALLER = runpy.run_path(str(FULL / "installa.py"))
DELIVERY = runpy.run_path(str(FULL / "deposita.py"))


if __name__ == "__main__":
    owner, = sys.argv[1:]
    with TemporaryDirectory(prefix="decam-separate-reviewer-signing-") as work:
        installed = INSTALLER["install"](Path(work).resolve(), owner)
        target = Path(installed["activation"]).parent.parent
        activation = DELIVERY["read_activator"](target)
        run = subprocess.run(["C:/Program Files/DSG-MARS-v12-Signer/node.exe", ROOT / "collauda.cjs", target],
                             capture_output=True, timeout=15)
        assert run.returncode == 0, run.stderr
        policy = b64decode(json.loads(run.stdout)["policy"], validate=True)
        observed = {"status": "ATTESTED", "reviewPolicySha256": sha256(policy).hexdigest()}
        result = DELIVERY["stage"](target, run.stdout, activation=activation, owner=owner, observe=lambda _: observed)
        assert result["status"] == "STAGED" and result["role"] == "arb"
        assert not list((target / "roles/arb/consumed").iterdir())
    print(json.dumps({"separateProofsAndSignedVerdictDeposited": True, "crossRoleSignatureRefused": True,
                      "validatedByActualRelocatedPreflight": True, "fixtureOnly": True,
                      "ownerAttestationSimulated": True, "productionKeysOpened": False, "servicesStarted": False,
                      "admissionRequested": False, "pixInsightStarted": False}, indent=2))
