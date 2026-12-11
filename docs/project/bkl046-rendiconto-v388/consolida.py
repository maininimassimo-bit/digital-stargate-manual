"""Verify the frozen sources and extend the knowledge and residual ledger."""
from hashlib import sha1, sha256
import json
from pathlib import Path
import sys


def require(condition, label):
    if not condition:
        raise ValueError(label)


def sha(raw):
    return sha256(raw).hexdigest()


def encode(obj):
    return (json.dumps(obj, sort_keys=True, indent=2, ensure_ascii=False, allow_nan=False) + "\n").encode()


def main(root, output):
    raw = (root / "fonti.json").read_bytes()
    pin = "08c6a0667f6683447d64f49bb5a7583a87a11a07fe88a74f59d3e406a1d8a455"
    require(sha(raw) == pin, "Source manifest pin")
    manifest = json.loads(raw)
    require(len(manifest["files"]) == 36 and len(manifest["archives"]) == len(manifest["lineage"]) == 3,
            "Frozen interval")
    files = {}
    for entry in manifest["files"]:
        path = entry["file"]
        content = (root / "fonti" / path).read_bytes()
        blob = sha1(f"blob {len(content)}\0".encode() + content).hexdigest()
        require(path not in files and (len(content), sha(content), blob)
                == (entry["bytes"], entry["sha256"], entry["gitBlob"]), path)
        files[path] = content
    k_bytes = files["v387/conoscenza-v387.json"]
    r_bytes = files["v387/rendiconto-v387.json"]
    require((sha(k_bytes), sha(r_bytes)) == ("62321550aaf33bf89f0830241d04a40b7d63892c7166228ec2d5b1f4a14aa61d",
                                            "d9b5bf2799cbc50290eaaa95fe0ffa5b49ed62542bf04b8e01af506435ceb8f4"),
            "Parent pins")
    k, r = json.loads(k_bytes), json.loads(r_bytes)
    require(r["knowledgeSha256"] == sha(k_bytes) and r["coverage"] == dict(criteria=14521, ownerCriteriaOpen=19,
            requirements=4920, scientificAxesOpen=25, scientificClosures=0, scientificFamiliesOpen=7), "Parent ledger")
    require(not k["finalKnowledgeAccepted"] and not r["finalKnowledgeAccepted"] and not r["completeGithubTransferVerified"]
            and len(r["axes"]) == 25 and all(row["open"] for row in r["axes"])
            and len(r["ownerCriteria"]) == 19 and all(row["status"] == "NOT_YET_SATISFIED" for row in r["ownerCriteria"]),
            "Inherited open requirements")
    path = "m20-lvm-sframe-apertures-20261209/"
    direct = json.loads(files[path+"diretto.json"])
    widths = json.loads(files[path+"larghezze.json"])
    filters = json.loads(files[path+"risposta-filtri.json"])
    apertures = json.loads(files[path+"aperture-complete.json"])
    reference = json.loads(files[path+"riferimento.json"])
    require(direct["exposure"] == 15922 and direct["fiberCentersInsideSquare"] == 663
            and not direct["absoluteFluxTransferQualified"] and direct["nativeExecutions"] == direct["scientificClosures"] == 0,
            "Exposure scope")
    require(widths["fibersCommonToAllWidths"] == reference["fiberCount"] == 563 and widths["repeatedIdentically"]
            and filters["fiberCount"] == 625 and apertures["apertures"] == 53, "Matched controls")
    require(sum("relativeImprovement" in fold for fold in apertures["folds"]) == 2, "Adequate geographic holdouts")
    evidence = dict(sourceManifestSha256=pin, parentArchive=manifest["parentArchive"],
                    sourceInterval=dict(base=manifest["base"], head=manifest["head"], commits=3),
                    publishedFilesVerified=len(files)-2, pairedArchivesVerified=3,
                    qa=dict(absoluteFlux=direct["qccAbsoluteFlux"], skyContinuum=direct["qccSkyContinuum"]),
                    bandwidth=widths, spectralReference=reference, nominalPassbands=filters,
                    completeVphasApertureHoldouts=apertures, nativeExecutions=0,
                    absolutePhotometryQualified=False, scientificClosures=0)
    notes = {
        "FILTER_COLOR/4": "The M20 LVM and VPHAS+ matched comparison constrains line leakage and relative morphology. "
                          "Two evaluable quadrants show lower held-out error with directly integrated LVM lines. "
                          "Absolute calibration and physical line-continuum separation remain unverified.",
        "DIFFUSE_BACKGROUND/3": "LVM contributes a spectroscopic relative morphology control distinct from SHASSA. "
                                "Incomplete quadrant support and the LVM sky continuum QA prevent absolute transfer.",
    }
    axes = [dict(row, additionalEvidenceV388=dict(note=notes[row["id"]], statusChanged=False))
            if row["id"] in notes else row for row in r["axes"]]
    require(sum("additionalEvidenceV388" in row for row in axes) == len(notes), "Evidence attached to residual rows")
    knowledge = encode(dict(k, schema="BKL046_KNOWLEDGE_INCREMENT_V388", baseVersion=387,
                            parentSha256=sha(k_bytes), incrementV388=evidence))
    ledger = encode(dict(r, schema="BKL046_RESIDUAL_LEDGER_V388", previousLedgerSha256=sha(r_bytes),
                         knowledgeSha256=sha(knowledge), axes=axes, reconciliationV388=evidence))
    output.mkdir()
    (output / "conoscenza-v388.json").write_bytes(knowledge)
    (output / "rendiconto-v388.json").write_bytes(ledger)


if __name__ == "__main__":
    main(*(Path(value) for value in sys.argv[1:]))
