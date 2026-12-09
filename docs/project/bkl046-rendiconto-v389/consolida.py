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
    pin = "c9b8345ebbb8da728a15bede82784cb98004963bc6cd60e94ec99e187b8693c6"
    require(sha(raw) == pin, "Source manifest pin")
    manifest = json.loads(raw)
    require(len(manifest["files"]) == 22 and len(manifest["archives"]) == len(manifest["lineage"]) == 6,
            "Frozen interval")
    files = {}
    for entry in manifest["files"]:
        path = entry["file"]
        content = (root / "fonti" / path).read_bytes()
        blob = sha1(f"blob {len(content)}\0".encode() + content).hexdigest()
        require(path not in files and (len(content), sha(content), blob)
                == (entry["bytes"], entry["sha256"], entry["gitBlob"]), path)
        files[path] = content
    k_bytes = files["v388/conoscenza-v388.json"]
    r_bytes = files["v388/rendiconto-v388.json"]
    require((sha(k_bytes), sha(r_bytes)) == ("fba724b357b8ad12f1848e95ef2075c6d9e41e3f2cd95e762ae0c645fdb0e8a2",
                                            "b892743cdb29eb5e082d88787f5d63b13c4755b9ea38e5c4724f5d78eca457f6"),
            "Parent pins")
    k, r = json.loads(k_bytes), json.loads(r_bytes)
    require(r["knowledgeSha256"] == sha(k_bytes) and r["coverage"] == dict(criteria=14521, ownerCriteriaOpen=19,
            requirements=4920, scientificAxesOpen=25, scientificClosures=0, scientificFamiliesOpen=7), "Parent ledger")
    require(not k["finalKnowledgeAccepted"] and not r["finalKnowledgeAccepted"] and not r["completeGithubTransferVerified"]
            and len(r["axes"]) == 25 and all(row["open"] for row in r["axes"])
            and len(r["ownerCriteria"]) == 19 and all(row["status"] == "NOT_YET_SATISFIED" for row in r["ownerCriteria"]),
            "Inherited open requirements")
    def record(slug, name="riscontro.json"):
        return json.loads(files[slug + "-20261209/" + name])
    kel = record("m20-lvm-pm-kel")
    integrated = record("m20-lvm-integrated-literature")
    coadd = record("m20-lvm-coadded-spectra")
    holdout = record("orion-noise-correction-held-pairs")
    covariance = record("n11b-orion-exact-aperture-covariance", "confronto.json")
    single = record("orion-n11b-single-exposure-covariance")
    require(all(report["nativeExecutions"] == report["scientificClosures"] == 0
                for report in (kel, integrated, coadd, holdout, covariance, single)), "Execution scope")
    require(kel["drpCount"] == 169 and kel["drpClosestFive"][0]["exposure"] == 15922
            and kel["drpClosestFive"][1]["separationArcmin"] > 3600 and kel["fibersCommon"] == 613,
            "Release coverage")
    require(integrated["dr20MatchedDirectAndDap"]["fibers"] == 1630
            and not integrated["exactFootprintMatchVerified"] and not integrated["absoluteFluxQualified"],
            "Independent literature comparison scope")
    require(coadd["identicalFiberSetAcrossWidths"] and not coadd["absoluteFluxQualified"]
            and all(row["fibers"] == 1620 and abs(row["sumOfFiberLines"]["nitrogenToHalpha"]
                    - row["linesOnCoaddedSpectra"]["nitrogenToHalpha"]) < .0001
                    for row in coadd["results"]["full"].values()), "DR20 matched coaddition")
    require(holdout["independentExposurePairs"] == 2 and holdout["totalCases"] == 176
            and not holdout["calibratedPhysicalNoise"], "Orion holdout scope")
    require(covariance["n11bSingleExposureOperator"] and covariance["orionDifferenceOperator"]
            and single["singleExposureBothFields"] and single["previousPairReplayVerified"]
            and not single["detectorCovarianceMeasured"], "Operator comparison scope")
    require(all(item["relativeGapN11BtoOrion"] > .10 for item in single["arms"]
                if item["scale"] == .05 and item["radius"] == .10)
            and max(abs(item["relativeGapN11BtoOrion"]) for item in single["arms"]
                if item["scale"] == .025) < .02, "Scale contrast")
    evidence = dict(sourceManifestSha256=pin, parentArchive=manifest["parentArchive"],
                    sourceInterval=dict(base=manifest["base"], head=manifest["head"], commits=6),
                    publishedFilesVerified=len(files)-2, pairedArchivesVerified=6,
                    spectralReference=dict(dr20Exposure=15922, dr20Rows=169, kelCommonFibers=kel["fibersCommon"],
                        literature=integrated["paperObservedFullPointing"],
                        matchedDr20=integrated["dr20MatchedDirectAndDap"], coadded=coadd["results"]),
                    covariance=dict(heldPairs=holdout["heldExposurePairs"], crossFieldMixed=covariance["configurations"],
                        crossFieldSingle=single["arms"], predictOrion=single["predictingOrion"],
                        predictN11B=single["predictingN11B"], detectorCovarianceMeasured=False),
                    absolutePhotometryQualified=False, nativeExecutions=0, scientificClosures=0)
    notes = {
        "FILTER_COLOR/4": "PM_KEL and direct spectral extraction agree relatively on the matched DR20 fibres. "
                          "The comparison with independent published M20 ratios continues to differ for nitrogen, "
                          "with no matched footprint and incomplete absolute flux calibration.",
        "NOISE_FLUX/3": "Orion and N11B single-exposure drizzle factors are close at 0.025 arcsec/pixel, but "
                         "the 0.10 arcsec aperture at the 0.05 arcsec/pixel scale preserves a cross-field gap "
                         "above 10 percent. Transfer is limited by geometry and input noise assumptions.",
    }
    axes = [dict(row, additionalEvidenceV389=dict(note=notes[row["id"]], statusChanged=False))
            if row["id"] in notes else row for row in r["axes"]]
    require(sum("additionalEvidenceV389" in row for row in axes) == len(notes), "Evidence attached to residual rows")
    knowledge = encode(dict(k, schema="BKL046_KNOWLEDGE_INCREMENT_V389", baseVersion=388,
                            parentSha256=sha(k_bytes), incrementV389=evidence))
    ledger = encode(dict(r, schema="BKL046_RESIDUAL_LEDGER_V389", previousLedgerSha256=sha(r_bytes),
                         knowledgeSha256=sha(knowledge), axes=axes, reconciliationV389=evidence))
    output.mkdir()
    (output / "conoscenza-v389.json").write_bytes(knowledge)
    (output / "rendiconto-v389.json").write_bytes(ledger)


if __name__ == "__main__":
    main(*(Path(value) for value in sys.argv[1:]))
