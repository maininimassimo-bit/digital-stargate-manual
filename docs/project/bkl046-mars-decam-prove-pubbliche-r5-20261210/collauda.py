"""Verify original isolation and common read access on the sealed proof replica."""
import json
from pathlib import Path
import runpy
import sys
from tempfile import TemporaryDirectory


ROOT = Path(__file__).resolve().parent
API = runpy.run_path(str(ROOT / "attestazione.py"))
DISTRIBUTION = ROOT.parent / "BKL046-MARS-DECam-Distribuzione-Ricevute-R5-20261210/pacchetto.py"
ACCESS = ROOT.parent / "BKL046-MARS-DECam-Installazione-Deployment-R5-20261210/collauda.py"
INSTALLED = Path("C:/ProgramData/DSG-DECam-V4/public")


def refuse(action, reason):
    try:
        action()
    except ValueError as error:
        assert str(error) == reason, str(error)
    else:
        raise AssertionError(reason)


if __name__ == "__main__":
    owner, = sys.argv[1:]
    rules, source = API["rules_and_transport"]()
    read = API["pinned"]
    read(DISTRIBUTION, "655b0ea8735d2bb229275123b7f9048c8d143192921535a974bdd441df2c46b2")
    read(ACCESS, "9c4093383403127a37940c3cc6c0da9241514520d4dbf97c60fb0f0c3e74ac03")
    distribution = runpy.run_path(str(DISTRIBUTION))
    ask = runpy.run_path(str(ACCESS))["ask"]
    helper = distribution["helpers"]()
    access = helper["load"](helper["ACCESS"])
    roles = distribution["ROLES"]
    ask(INSTALLED / "rq/key.json", roles["arb"], [], [0x120089])
    ask(INSTALLED / "arb/key.json", roles["rq"], [], [0x120089])
    with TemporaryDirectory(prefix="decam-sealed-proof-") as work:
        proof_root = Path(work).resolve() / "proofs"
        helper["create"](proof_root, distribution["compartments"](owner)[""], access)
        for leaf, pin in (("verifica.cjs", API["VERIFIER_PIN"]), ("prove-pubbliche.json", API["BUNDLE_PIN"])):
            path = proof_root / leaf
            data = read(ROOT / leaf, pin, 16384)
            helper["write_once"](path, data)
            for principal in roles.values():
                ask(path, principal, [0x120089], [2, 4, 0x10000, 0x40000, 0x80000])
        proof = API["proof"](rules, proof_root)
        original = source["commissioned"](rules)
        assert all(proof[field] == original[field] for field in ("trust", "trustSha256", "selfProofsVerified"))
        with (proof_root / "prove-pubbliche.json").open("ab") as writer:
            writer.write(b" ")
        refuse(lambda: API["proof"](rules, proof_root), "DECAM_PUBLIC_PROOF_PIN")
    live = API["live"]()
    assert live["status"] in ("PENDING_OWNER_ATTESTATION", "ATTESTED")
    print(json.dumps({"sameFiveSelfProofs": True, "roleIsolationConfirmed": True,
                      "restrictedAccessCheckPassedForAllFourRoles": True, "writeDeleteAndAclDenied": True,
                      "modifiedBundleRejected": True, "liveAttestation": live["status"],
                      "bundleSha256": API["BUNDLE_PIN"], "tokenUsedForLiveAttestation": "interactive",
                      "originalAclsChanged": False, "admissionRequested": False, "pixInsightStarted": False}, indent=2))
