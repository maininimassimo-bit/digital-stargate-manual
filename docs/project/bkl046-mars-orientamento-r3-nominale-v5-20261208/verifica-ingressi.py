"""Read the preserved evidence before staging the combined Session 0 and graphical replica."""
from hashlib import sha256
import json
from pathlib import Path
import sys


def load(path):
    raw = path.read_bytes()
    return json.loads(raw), sha256(raw).hexdigest()


def main(package, graphical_report, recovery_report, result):
    package_pin = "4b6b3eeafd3c3e2cac1c53b06a55f2e1b7148cc3550e5c120eb45813640a8e62"
    manifest, pin = load(package / "manifest-scm.json")
    assert pin == package_pin
    files = manifest["files"]
    assert len(files) == 58
    leaves = set()
    for entry in files:
        name = Path(entry["file"])
        assert len(name.parts) == 2 and name.parts[0] == "probe" and ".." not in name.parts
        leaf = package / name
        assert leaf.resolve(strict=True) == leaf and name not in leaves
        leaves.add(name)
        raw = leaf.read_bytes()
        assert len(raw) == entry["bytes"] and sha256(raw).hexdigest() == entry["sha256"]
    graphics, graphics_pin = load(graphical_report)
    assert graphics["realQtWindow"] and graphics["observerKeyDpapiFixture"]
    assert graphics["signed"]["releaseVerified"] and graphics["signed"]["operatorVaultReads"] == 3
    assert graphics["forgedWindow"]["closeVaultReads"] == 0
    assert not graphics["issuerServiceTokenTested"] and not graphics["canonicalRegistryAccessed"]
    recovery, recovery_pin = load(recovery_report)
    assert recovery["status"] == "PASSED" and len(recovery["checks"]) == 3
    assert all(not row["serviceStartsDuringRecovery"] and row["replicaPreserved"] for row in recovery["checks"])
    assert recovery["checks"][-1]["nativeStart"] == 0 and recovery["checks"][-1]["observedState"] == "Running"
    output = dict(schema="BKL046_ZTF_R3_COMBINED_REPLICA_INPUTS_V1", packageSha256=pin, packageMembers=58,
        graphicalReplicaSha256=graphics_pin, recoveryReplicaSha256=recovery_pin,
        heldEvidence=dict(qtRealWindow=True, sameUserFixturePermits=3, distinctScmRecoveryCheckpoints=3),
        requiredSameAttempt=dict(serviceTokenSession=0, restrictedServiceSid=True, realInteractiveWitness=True,
            verifyPeerPidAndCreationTimeBeforePipe=True, witnessActions=["START","CLOSE","RELEASE"],
            ordinaryExitVerified=True, forgedCloseVaultReads=0, alteredExitBlocksRelease=True),
        combinedCandidateQualified=False, nativeAdmission=False, pixInsightStarted=False)
    with result.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(output, stream, sort_keys=True, indent=2, allow_nan=False)
        stream.write("\n")


if __name__ == "__main__":
    main(*(Path(value) for value in sys.argv[1:]))
