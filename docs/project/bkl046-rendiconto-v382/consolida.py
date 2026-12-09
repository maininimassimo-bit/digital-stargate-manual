"""Reconcile five matched science packages without changing residual dispositions."""
from hashlib import sha1,sha256
import json
from pathlib import Path
import sys

PIN = "4d25007812c213c922359275c7f5ebe298327c209dbc2e7abbf565ca42df1ff2"
PARENT = ("43e7aabab559f63e5caf0a1bd5169afe61f3709220b3aa0a44cd15c335acb288",
          "08cbc7b64cff95398916fc8854e29367d18cd2bb0f8046c479194e7e31d69c7b")
COVERAGE = dict(criteria=14521, ownerCriteriaOpen=19, requirements=4920,
                scientificAxesOpen=25, scientificClosures=0, scientificFamiliesOpen=7)


def require(ok, label):
    if not ok:
        raise ValueError(label)


def sha(value):
    return sha256(value).hexdigest()


def encode(value):
    return (json.dumps(value, sort_keys=True, indent=2, ensure_ascii=False, allow_nan=False)+"\n").encode()


def load(root):
    raw = (root/"fonti.json").read_bytes()
    require(sha(raw)==PIN, "Source manifest changed")
    manifest = json.loads(raw)
    pins = {}
    content = {}
    for entry in manifest["files"]:
        file = entry["file"]
        raw = (root/"fonti"/file).read_bytes()
        blob = sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest()
        require(file not in pins and (len(raw),sha(raw),blob)==(entry["bytes"],entry["sha256"],entry["gitBlob"]), file)
        pins[file] = entry
        content[file] = raw
    lineage = manifest["lineage"]
    require(len(pins)==17 and len(lineage)==5 and len(manifest["archives"])==5, "Frozen scope")
    require(lineage[0]["parent"]==manifest["base"] and lineage[-1]["commit"]==manifest["head"]
            and all(a["commit"]==b["parent"] for a,b in zip(lineage,lineage[1:])), "Lineage")
    archives = {entry["file"]:entry for entry in manifest["archives"]}
    require(len(archives)==5 and all(entry["copies"]==["H","K"] for entry in archives.values()), "Custody scope")
    require(all(pins[path]["members"] and archives[pins[path]["archive"]]["commit"]==pins[path]["commit"]
                for path in pins if not path.startswith("v381/")), "Archive verification")
    require(all(pins[path]["members"] and pins[path]["archive"]==manifest["parentArchive"]["file"]
                for path in pins if path.startswith("v381/")), "Parent archive verification")
    return manifest, pins, content


SUFFIX = "-20261209/riscontro.json"


def science(files):
    reports={key:json.loads(files[path+SUFFIX]) for key,path in {
        "transfer":"orion-drizzle-pixfrac-fixed-support-transfer",
        "mc":"orion-drizzle-aperture-output-covariance",
        "basis":"orion-drizzle-aperture-linear-covariance",
        "donors":"m20-diffuse-mask-frozen-real-donors",
        "vphas":"m20-vphas-mask-joint-differential",
    }.items()}
    tr,mc,basis,donors,vphas=(reports[x] for x in ("transfer","mc","basis","donors","vphas"))
    require(all(x["nativeExecutions"]==0 and x["scientificClosures"]==0 for x in reports.values()),
            "Science disposition changed")
    require(tr["priorByteReproduced"] and tr["uniqueExposurePairs"]==2
            and not tr["detectorNoiseIsolated"] and len(tr["results"])==44,
            "Orion cohort")
    short_lag=[item for key,item in tr["summary"].items() if key.split("/")[2]=="0.05"]
    require(len(short_lag)==8 and all(x["n"]==x["increased"] for x in short_lag)
            and {x["n"] for x in short_lag}=={5,17},"Orion sign transfer")
    require(mc["priorByteReproduced"] and mc["simulationsPerContext"]==256
            and mc["uniqueExposurePairs"]==2 and mc["zeroPlaneResponseChecked"]
            and len(mc["cases"])==176 and not mc["excluded"]
            and all(x["estimates"]["ratio"]>1 for x in mc["cases"])
            and not mc["physicalDetectorCalibrated"], "Orion covariance simulation")
    require(basis["priorByteReproduced"] and basis["exactWithinLinearModel"]
            and len(basis["rows"])==16 and not basis["detectorCovarianceMeasured"]
            and all(x["exactRatio"]>1. and x["superpositionRelativeL2"]<1e-7 for x in basis["rows"]),
            "Orion linear control")
    discrepancy=max(abs(x["relativeMonteCarloRatioError"]) for x in basis["rows"])
    require(.0838<discrepancy<.084,"Exact-model discrepancy")
    require(donors["priorKnownMaskReproduced"] and donors["heldNightNegativeControlPassed"]
            and donors["maskGeneratedBeforeInjection"] and not donors["masksUseKnownInjections"]
            and donors["sharedNightCount"]==4 and len(donors["rows"])==120
            and not donors["productionRuleQualified"], "Independent donor scope")
    require(all(row["results"][key]["signalPass"]==row["results"]["unmasked"]["signalPass"]
                for row in donors["rows"] for key in ("donors2of3","donors3of3")),
            "Donor mask threshold crossings")
    require(vphas["priorReportsReplayed"] and vphas["referenceUsesNoZtfIntensity"]
            and vphas["maskedTrainingOnly"] and vphas["sharedSignalAndSumInvariants"]
            and vphas["referenceRankableCells"]==124 and len(vphas["arms"])==10
            and not any(a["passesAll"] for a in vphas["arms"])
            and not vphas["productionRuleQualified"], "VPHAS control disposition")
    arm,=[a for a in vphas["arms"] if a["mask"]=="continuumResidual/bright" and a["multiplier"]==1.]
    require(len(arm["transients"])==8 and all(t["passThreshold"] for t in arm["transients"])
            and arm["maxHeldP90Ratio"]>1.16 and not arm["passP90"], "VPHAS tradeoff")
    return dict(orion=dict(exposurePairs=2,transferConfigurations=44,monteCarloConfigurations=176,
                            exactConfigurations=16,maxRelativeMonteCarloDiscrepancy=discrepancy),
                m20=dict(donorComparisons=120,donorPassChanges=0,vphasReferenceCells=124,
                         combinedArms=10,passingCombinedArms=0,
                         brightResidualHuber=dict(minRetained=min(t["retained"] for t in arm["transients"]),
                                                 p90Ratio=arm["maxHeldP90Ratio"])),
                nativeExecutions=0,scientificClosures=0)


def main(root, output):
    manifest, pins, content = load(root)
    k_raw = content["v381/conoscenza-v381.json"]
    r_raw = content["v381/rendiconto-v381.json"]
    require((sha(k_raw),sha(r_raw))==PARENT, "Parent file pins")
    k, r = json.loads(k_raw),json.loads(r_raw)
    require(k["schema"]=="BKL046_KNOWLEDGE_INCREMENT_V381" and r["schema"]=="BKL046_RESIDUAL_LEDGER_V381"
            and r["knowledgeSha256"]==sha(k_raw) and r["coverage"]==COVERAGE
            and not r["completeGithubTransferVerified"] and not k["finalKnowledgeAccepted"]
            and not r["finalKnowledgeAccepted"], "Parent state")
    require(len(r["axes"])==25 and all(x["open"] for x in r["axes"])
            and len(r["ownerCriteria"])==19 and all(x["status"]=="NOT_YET_SATISFIED" for x in r["ownerCriteria"]),
            "Inherited open rows")
    notes = {
        "CFA_DITHER_DRIZZLE/2": "Independent Orion F658N exposures reproduce the short-lag increase on identical support. Native geometry and generalization stay open.",
        "NOISE_FLUX/1": "Aperture variance on Orion depends on the modeled output covariance. The direct linear calculation checks a subset of the Monte Carlo results; physical detector covariance remains open.",
        "DIFFUSE_BACKGROUND/1": "Frozen real M20 donor masks do not change any threshold decisions. Independent VPHAS masking plus a robust differential fit recovers the individual synthetic signals but exceeds the held-out background limit.",
        "DIFFUSE_BACKGROUND/3": "No joint VPHAS control meets both the retention/leakage and held-out background tests. Actual diffuse signal and native verification remain open.",
    }
    axes = [dict(row,additionalEvidenceV382=dict(note=notes[row["id"]],statusChanged=False))
            if row["id"] in notes else row for row in r["axes"]]
    require({row["id"] for row in axes if "additionalEvidenceV382" in row}==notes.keys(),"Science-axis binding")
    evidence = dict(science=science(content),
                    sourceManifestSha256=PIN, parentArchive=manifest["parentArchive"],
                    sourceInterval=dict(base=manifest["base"],head=manifest["head"],commits=5),
                    publishedFilesVerified=len(pins)-2,pairedArchivesVerified=5,nativeExecutions=0)
    knowledge = dict(k,schema="BKL046_KNOWLEDGE_INCREMENT_V382",baseVersion=381,parentSha256=sha(k_raw),incrementV382=evidence)
    data = encode(knowledge)
    ledger = dict(r,schema="BKL046_RESIDUAL_LEDGER_V382",knowledgeSha256=sha(data),
                  previousLedgerSha256=sha(r_raw),axes=axes,reconciliationV382=evidence)
    for key in r.keys()-{"schema","knowledgeSha256","previousLedgerSha256","axes"}:
        require(ledger[key]==r[key],key)
    for old,new in zip(r["axes"],axes,strict=True):
        require({key:value for key,value in new.items() if key!="additionalEvidenceV382"}==old,old["id"])
    for key in k.keys()-{"schema","baseVersion","parentSha256"}:
        require(knowledge[key]==k[key],key)
    output.mkdir()
    (output/"conoscenza-v382.json").write_bytes(data)
    (output/"rendiconto-v382.json").write_bytes(encode(ledger))


if __name__ == "__main__":
    main(*(Path(value) for value in sys.argv[1:]))
