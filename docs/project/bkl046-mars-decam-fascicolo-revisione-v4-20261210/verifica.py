"""Verify the immutable inputs for review of the BKL-046 DECam V4 launcher."""

import argparse
from base64 import b64decode
from hashlib import sha256
import json
from pathlib import Path
import subprocess


ROOT = Path(__file__).resolve().parent.parent
REPO = "maininimassimo-bit/digital-stargate-manual"
PARTS = {
    "Bootstrap-Padre-V4": ("63fd4a39be03b52058940ef5a05867450b2778bd",
                           ("launcher-sorgenti.zip", "manifest-candidato.json", "riscontro-fd3.json")),
    "Sessione-V4-Integrata": ("bf1ccea8278eee0665d08b0ec0312e14e9de0942", ("sessione.cjs", "riscontro.json")),
    "Identita-V4": ("55a47ac63f0ed67fa018fc40fdaf122a2b0f00fb", ("trust-candidato.json", "servizi-verificati.json")),
    "Materiale-SCM": ("c57ec2aa9397569f5bd874f32eb1b65e86034c64", ("riscontro.json", "verifica.json")),
    "Rilascio-Vivo-SCM": ("295ffa031702d7c4d77682aa1bf89c8e4c8571e5", ("riscontro.json",)),
}


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def digest(raw):
    return sha256(raw).hexdigest()


def read(gh, folder, requested, commit):
    relative = f"docs/project/{folder.lower()}/{requested}"
    endpoint = f"repos/{REPO}/contents/{relative}?ref={commit}"
    result = subprocess.run([gh, "api", endpoint], capture_output=True, check=True, timeout=20)
    blob = json.loads(result.stdout)
    require(blob["type"] == "file" and blob["path"] == relative and blob["encoding"] == "base64",
            f"unexpected GitHub object: {relative}")
    raw = b64decode("".join(blob["content"].splitlines()), validate=True)
    require(len(raw) == blob["size"] and raw == (ROOT / folder / requested).read_bytes(),
            f"published bytes differ: {relative}")
    return raw, {"commit": commit, "path": relative, "blob": blob["sha"], "sha256": digest(raw), "size": len(raw)}


def document(raw, part, filename="riscontro.json"):
    return json.loads(raw[part, filename])


def audit(gh):
    raw, files = {}, []
    for part, (commit, names) in PARTS.items():
        folder = f"BKL046-MARS-DECam-{part}-20261210"
        for name in names:
            data, metadata = read(gh, folder, name, commit)
            raw[part, name] = data
            files.append(metadata)
    manifest = document(raw, "Bootstrap-Padre-V4", "manifest-candidato.json")
    archive = raw["Bootstrap-Padre-V4", "launcher-sorgenti.zip"]
    require(manifest["archive"] == {"sha256": digest(archive), "size": len(archive)} and
            manifest["nativeLaunchQualified"] is False, "bootstrap manifest scope")
    bootstrap = document(raw, "Bootstrap-Padre-V4", "riscontro-fd3.json")
    require(bootstrap["actualBootstrapFd3Bound"] and bootstrap["subjectHandoffRejected"] and
            bootstrap["replicaReservationHeld"] and bootstrap["releaseCalls"] == bootstrap["awardCalls"] == 0,
            "bootstrap negative case")
    session = document(raw, "Sessione-V4-Integrata")
    cases = {case["mode"]: case for case in session["cases"]}
    require(session["installedFd3AdapterWrapper"] and session["producerScientificPixelsSimulated"] and
            cases["valid"]["actualStageReceipts"] == 3 and cases["valid"]["releaseAfterParentExit"] and
            cases["replayedObservation"]["releaseCalls"] == 0, "integrated session evidence")
    require(document(raw, "Materiale-SCM", "verifica.json")["verifiedSignatures"] == 2,
            "restricted signing material evidence")
    release = document(raw, "Rilascio-Vivo-SCM")
    evidence = release["evidence"]
    record = evidence["release"]["record"]
    require(release["verified"] and release["temporaryServiceRemoved"] and evidence["restricted"] and
            evidence["session"] == 0 and evidence["observerSession"] > 0 and evidence["sameReadback"] and
            evidence["signedClose"]["verified"] and evidence["release"]["releaseReplayRejected"] and
            evidence["release"]["parentHandleExitCode"] == record["parentExitCode"] == 0 and
            record["reservation"] == evidence["windowProof"]["reservation"], "signed close and release evidence")
    release_source = PARTS["Rilascio-Vivo-SCM"][0]
    for leaf, key in (("acquired", "acquiredSha256"), ("original", "originalSha256"), ("released", "receiptSha256")):
        data, meta = read(gh, "BKL046-MARS-DECam-Rilascio-Vivo-SCM-20261210",
                          f"{record['reservation']}-{leaf}.json", release_source)
        require(digest(data) == record[key], f"release record drift: {leaf}")
        files.append(meta)
    trust = raw["Identita-V4", "trust-candidato.json"]
    require(digest(trust) == "fb77a6a007f3f49f12832c0d36aec1c01fc5c2e852b8373f0cddb59a4b313906",
            "trust candidate drift")
    return {"schema": "BKL046_DECAM_V4_REVIEW_INPUTS_V1", "operation": manifest["operation"],
            "evidenceFiles": files, "trustCandidateSha256": digest(trust),
            "baseLauncherMembers": len(manifest["members"]), "releaseReservationReplica": record["reservation"],
            "installationReady": False, "nativeAdmissionRequested": False, "scientificValidationClaimed": False,
            "pending": ["PRODUCTION_SERVICE_BINDING", "OWNER_TRUST_ATTESTATION", "ARB_AND_RQ",
                        "SIGNED_DEPLOYMENT", "CANONICAL_R4_ADMISSION"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--gh", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = audit(args.gh)
    encoded = (json.dumps(result, indent=2, sort_keys=True) + "\n").encode("utf-8")
    if args.output.exists():
        require(args.output.read_bytes() == encoded, "review inputs differ from frozen manifest")
    else:
        with args.output.open("xb") as file:
            file.write(encoded)
    print(json.dumps({"filesChecked": len(result["evidenceFiles"]), "manifestSha256": digest(encoded)}))


if __name__ == "__main__":
    main()
