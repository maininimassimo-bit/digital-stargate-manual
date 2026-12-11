"""Reconcile five matched science packages without changing residual dispositions."""
from hashlib import sha1,sha256
import json
from pathlib import Path
import sys

PIN = "dd6524494b91767fa155ea392ae38f56e49d763773665b748f32504c9e280489"
PARENT = ("7266b21c0f3ce377b7d552f0c0612271d22b2e5acf6dbf399a03254fdf3cbbd0",
          "1a59409b18e31360d7ad722aedb754ee547a16262a72571b5c3ab86b4031553f")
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
                for path in pins if not path.startswith("v380/")), "Archive verification")
    require(all(pins[path]["members"] and pins[path]["archive"]==manifest["parentArchive"]["file"]
                for path in pins if path.startswith("v380/")), "Parent archive verification")
    return manifest, pins, content


SUFFIX = "-20261209/riscontro.json"


def science(files):
    reports={key:json.loads(files[path+SUFFIX]) for key,path in {
        "injection":"acs-ngc104-transition-mask-injection-transfer",
        "exposures":"n11b-drizzle-exposure-difference-correlation",
        "matched":"n11b-drizzle-pixfrac-fixed-support",
        "constant":"n11b-drizzle-independent-input-noise",
        "err":"n11b-drizzle-err-input-noise",
    }.items()}
    inj,exposures,matched,constant,err=(reports[x] for x in ("injection","exposures","matched","constant","err"))
    require(all(x["nativeExecutions"]==0 and x["scientificClosures"]==0 for x in reports.values()),
            "Science disposition changed")
    require(inj["priorByteReproduced"] and inj["matchedTrials"]==4 and inj["longExposures"]==inj["sources"]==1,
            "NGC104 case roster")
    transition,outside=(inj["summary"][key] for key in ("transition","exterior"))
    require(transition["clean"]==outside["clean"]==32 and transition["uniquePixelPositions"]==8
            and transition["maskOverlapOver1Pct"]==24, "NGC104 site support")
    require(all(arm["recovered"]["64"]=={"direct":0,"wing":0,"reference":4}
                for arm in transition["arms"].values())
            and all(arm["recovered"]["64"]=={"direct":32,"wing":32,"reference":32}
                for arm in outside["arms"].values()), "NGC104 detection envelope")
    require(len(exposures["rows"])==48 and len(exposures["uniquePairs"])==4
            and exposures["baselineReportsReproduced"]==3 and matched["priorByteReproduced"]
            and len(matched["rows"])==24 and matched["uniqueExposurePairs"]==4,
            "N11B matched support")
    selected=[matched["summary"][f"{scale}/0.05/{axis}"] for scale in (.025,.05) for axis in ("x","y")]
    require(all(x["correlationIncreased"]==x["n"]==12 for x in selected),"Matched sign")
    require(constant["matchesObservedMask"] and constant["priorByteReproduced"]
            and err["fixedDqAndOutputSupport"] and err["simulationSeedPreserved"]
            and err["priorEmpiricalByteReproduced"] and not err["physicalDetectorCalibrated"]
            and constant["simulationsPerContext"]==err["simulationsPerContext"]==128
            and constant["uniqueExposurePairs"]==err["uniqueExposurePairs"]==4,
            "Simulation scope")
    summaries={}
    for lag in ("0.05","0.1"):
        from_unit=[item for key,item in constant["summary"].items() if key.split("/")[1]==lag]
        from_err=[item for key,item in err["summary"].items() if key.split("/")[1]==lag]
        unit=sum(x["observedWithin"] for x in from_unit)
        mapped=sum(x["unitWithin"] for x in from_err)
        per_pixel=sum(x["errWithin"] for x in from_err)
        require(len(from_unit)==len(from_err)==4 and unit==mapped and sum(x["n"] for x in from_err)==48,
                "Comparable simulation count")
        summaries[lag]=dict(contexts=48,constantWithin=unit,errWithin=per_pixel,
                            errBelow=sum(x["errBelow"] for x in from_err))
    require(summaries["0.05"]["constantWithin"]==summaries["0.05"]["errWithin"]==44
            and summaries["0.1"]==dict(contexts=48,constantWithin=41,errWithin=42,errBelow=6),
            "Simulation outcomes")
    return dict(ngc104=dict(longExposures=1,trialConfigurations=4,uniqueTransitionPositions=8,
                            transitionCounts=dict(direct=0,wing=0,reference=4),thresholdContrast=64),
                n11b=dict(exposurePairs=4,matchedConfigurations=24,shortLagCorrelationIncreased=[12]*4,
                           intervalCountsByLag=summaries,detectorCalibrationComplete=False),
                nativeExecutions=0,scientificClosures=0)


def main(root, output):
    manifest, pins, content = load(root)
    k_raw = content["v380/conoscenza-v380.json"]
    r_raw = content["v380/rendiconto-v380.json"]
    require((sha(k_raw),sha(r_raw))==PARENT, "Parent file pins")
    k, r = json.loads(k_raw),json.loads(r_raw)
    require(k["schema"]=="BKL046_KNOWLEDGE_INCREMENT_V380" and r["schema"]=="BKL046_RESIDUAL_LEDGER_V380"
            and r["knowledgeSha256"]==sha(k_raw) and r["coverage"]==COVERAGE
            and not r["completeGithubTransferVerified"] and not k["finalKnowledgeAccepted"]
            and not r["finalKnowledgeAccepted"], "Parent state")
    require(len(r["axes"])==25 and all(x["open"] for x in r["axes"])
            and len(r["ownerCriteria"])==19 and all(x["status"]=="NOT_YET_SATISFIED" for x in r["ownerCriteria"]),
            "Inherited open rows")
    notes = {
        "SATURATION_BLEND/4": "A second field, NGC104, transfers the fixed-mask injection method. One long exposure leaves zero transition recoveries at the largest contrast in both recompositions and four in the short reference; independent-domain uncertainty remains open.",
        "CFA_DITHER_DRIZZLE/2": "On fixed four-projection support in N11B, pixfrac increases short-lag residual correlation in every matched configuration; native geometry and transfer remain open.",
        "NOISE_FLUX/1": "For N11B, adding diagonal FLC ERR changes the long-lag conditional interval membership from 41 to 42 of 48 repeated contexts. Detector covariance and physical calibration remain open.",
    }
    axes = [dict(row,additionalEvidenceV381=dict(note=notes[row["id"]],statusChanged=False))
            if row["id"] in notes else row for row in r["axes"]]
    require({row["id"] for row in axes if "additionalEvidenceV381" in row}==notes.keys(),"Science-axis binding")
    evidence = dict(science=science(content),
                    sourceManifestSha256=PIN, parentArchive=manifest["parentArchive"],
                    sourceInterval=dict(base=manifest["base"],head=manifest["head"],commits=5),
                    publishedFilesVerified=len(pins)-2,pairedArchivesVerified=5,nativeExecutions=0)
    knowledge = dict(k,schema="BKL046_KNOWLEDGE_INCREMENT_V381",baseVersion=380,parentSha256=sha(k_raw),incrementV381=evidence)
    data = encode(knowledge)
    ledger = dict(r,schema="BKL046_RESIDUAL_LEDGER_V381",knowledgeSha256=sha(data),
                  previousLedgerSha256=sha(r_raw),axes=axes,reconciliationV381=evidence)
    for key in r.keys()-{"schema","knowledgeSha256","previousLedgerSha256","axes"}:
        require(ledger[key]==r[key],key)
    for old,new in zip(r["axes"],axes,strict=True):
        require({key:value for key,value in new.items() if key!="additionalEvidenceV381"}==old,old["id"])
    for key in k.keys()-{"schema","baseVersion","parentSha256"}:
        require(knowledge[key]==k[key],key)
    output.mkdir()
    (output/"conoscenza-v381.json").write_bytes(data)
    (output/"rendiconto-v381.json").write_bytes(encode(ledger))


if __name__ == "__main__":
    main(*(Path(value) for value in sys.argv[1:]))
