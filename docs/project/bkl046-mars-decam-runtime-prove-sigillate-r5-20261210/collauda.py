"""Verify that the relocated service reaches attestation using its packaged proofs."""
import json
from pathlib import Path
import runpy
import subprocess
import sys
from tempfile import TemporaryDirectory


ROOT = Path(__file__).resolve().parent
PACKAGE = runpy.run_path(str(ROOT / "pacchetto.py"))
ACCESS = ROOT.parent / "BKL046-MARS-DECam-Installazione-Deployment-R5-20261210/collauda.py"
ORIGINAL = ROOT.parent / "BKL046-MARS-DECam-Distribuzione-Ricevute-R5-20261210"
MANIFEST_PIN = "4c3003d4b47a6fe73ae48d1d81eba8637cf6d1672f7064d183418217d7194d88"
ARCHIVE_PIN = "84ca651c3c3e1c9da3f6fa0c3b641990daaacdec527ada0799c0f9248ab740b1"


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
    checked = api["checked"]
    checked(ACCESS, "9c4093383403127a37940c3cc6c0da9241514520d4dbf97c60fb0f0c3e74ac03")
    ask = runpy.run_path(str(ACCESS))["ask"]
    manifest = checked(ROOT / "manifest-runtime.json", MANIFEST_PIN)
    archive = checked(ROOT / "receiver-runtime.zip", ARCHIVE_PIN)
    original = api["inspect"]((ORIGINAL / "manifest-runtime.json").read_bytes(),
                              (ORIGINAL / "receiver-runtime.zip").read_bytes())
    current = api["inspect"](manifest, archive)
    assert {name for name in original if original[name] != current[name]} == {api["ENTRY"]}
    assert len(current) == len(original) + len(PACKAGE["MEMBERS"]) == 83
    with TemporaryDirectory(prefix="decam-receipt-sealed-runtime-") as work:
        root = Path(work).resolve()
        attestations = []

        def verify(target, attest=False):
            entry = target / api["ENTRY"]
            service = runpy.run_path(str(entry))
            verifier, _ = service["TRUST"]
            assert verifier.is_relative_to(target)
            for name in PACKAGE["MEMBERS"]:
                for sid in api["ROLES"].values():
                    ask(verifier.parent / name, sid, [0x120089], [2, 4, 0x10000, 0x40000, 0x80000])
            proof = service["load"](service["TRUST"])
            rules, source = proof["rules_and_transport"]()
            assert proof["proof"](rules)["selfProofsVerified"] == 5
            if attest:
                # This is the exact trust hook invoked by main() after validating the service token.
                attestations.append(proof["live"]())
            return entry, proof, rules

        stage = lambda m, z: api["stage"](root, m, z, owner=owner, verify_fixture=verify)
        refuse(lambda: stage((ORIGINAL / "manifest-runtime.json").read_bytes(),
                             (ORIGINAL / "receiver-runtime.zip").read_bytes()), "DECAM_RECEIPT_PACKAGE_STAGE_PINS")
        installed = stage(manifest, archive)
        entry, proof, rules = verify(installed, attest=True)
        assert len(attestations) == 1 and attestations[0]["status"] in ("PENDING_OWNER_ATTESTATION", "ATTESTED")
        blocked = subprocess.run([sys.executable, "-I", "-S", "-B", entry, "arb", "a" * 64],
                                 capture_output=True, timeout=5)
        assert blocked.returncode == 13 and blocked.stderr.strip() == b"DECAM_RECEIPT_SERVICE_CONTEXT", blocked.stderr
        bundle = Path(proof["ROOT"]) / "prove-pubbliche.json"
        with bundle.open("ab") as writer:
            writer.write(b" ")
        refuse(lambda: proof["proof"](rules), "DECAM_PUBLIC_PROOF_PIN")
    print(json.dumps({"files": 83, "originalBundleRejected": True, "replicaEntrypointDirectLaunchRejected": True,
                      "relocatedServiceTrustHookVerified": True, "fiveSealedProofsVerified": True,
                      "fourRestrictedRoleAclChecks": True, "alteredProofRejected": True,
                      "liveAttestation": attestations[0]["status"], "actualServiceStarted": False,
                      "admissionRequested": False, "pixInsightStarted": False}, indent=2))
