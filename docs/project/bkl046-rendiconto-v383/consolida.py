"""Reconcile five matched science packages without changing residual dispositions."""
from hashlib import sha1,sha256
import json
from pathlib import Path
import sys

PIN = "e44d01734746aee92002813c61092093e5c1c1e75526af863d1a7a44eda1ccdb"
PARENT = ("2c13fa020c736581905b00d5ecc7b892695d88455972dbb34ff465f796c0dab4",
          "1d66580dc5142f07bc860a2a1d7480023d582307b77f264ff451eebc3c4a0539")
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
                for path in pins if not path.startswith("v382/")), "Archive verification")
    require(all(pins[path]["members"] and pins[path]["archive"]==manifest["parentArchive"]["file"]
                for path in pins if path.startswith("v382/")), "Parent archive verification")
    return manifest, pins, content


SUFFIX = "-20261209/"


def science(files):
    references={
        "contrasts":("m20-vphas-mask-observed-contrasts","riscontro.json"),
        "sky":("ztf-orion-cygnus-background-uncorrected-baseline","esito.json"),
        "constant":("ztf-diffuse-background-robust-constant","riscontro.json"),
        "columns":("ngc6341-adc-wings-directional-exclusion","riscontro.json"),
        "controls":("ngc6341-adc-wings-directional-clean-controls","riscontro.json"),
    }
    raw,sky,constant,wings,controls=(json.loads(files[a+SUFFIX+b]) for a,b in references.values())
    require(all(x["nativeExecutions"]==x["scientificClosures"]==0 for x in (raw,sky,constant,wings,controls)),
            "Science disposition changed")
    require(raw["priorByteReproduced"] and raw["maskedOnlyDuringFit"] and raw["referenceUsesNoZtfIntensity"]
            and not raw["absoluteFluxValidated"] and len(raw["arms"])==4, "Observed M20 contrast scope")
    selected,=[arm for arm in raw["arms"] if arm["mask"]=="ha/bright"]
    r=selected["ranks"][0]
    require(r["rank"]=="haContinuumResidual" and r["n"]==27 and r["summary"]["madDecreased"]==19
            and r["summary"]["medianMad"]>r["summary"]["medianUnmaskedHuberMad"],
            "M20 MAD endpoints")
    require(all(pair["positive"]==pair["unmaskedHuberPositive"]
                for arm in raw["arms"] for rank in arm["ranks"] for pair in rank["pairs"]),
            "Positive-visit count")
    require(sky["priorReportsByteReproduced"]==2 and sky["uniqueFields"]==2
            and sky["fixedSectorSupport"] and not sky["absoluteBackgroundValidated"],"Background control scope")
    spatial={name:report["arms"][0]["quantiles"]["90"]["relativeToConstant"]["improved"]
             for name,report in sky["fields"].items()}
    require(spatial=={"Orion":23,"Cygnus":17}
            and all(a["quantiles"]["90"]["improved"]==24 for field in sky["fields"].values()
                    for a in field["arms"]), "Observed background controls")
    require(constant["previousConstantByteReproduced"] and constant["fieldCount"]==3
            and constant["zeroSumChecked"] and all(not row["passedJoint"] for f in constant["fields"].values()
                    for arm in f["arms"] for row in arm["synthetic"]), "Robust constant dispositions")
    require(len(wings["rows"])==307 and wings["priorReportReproduced"]
            and wings["samePixelCountsInRowColumnArms"] and not wings["physicalDetectorResponseIsolated"]
            and len(controls["rows"])==1151 and controls["previousCoreControlReproduced"]
            and controls["pairedReferenceExposuresOnly"], "ADC evidence scope")
    flag=wings["summary"]["true"]["arms"]
    require(wings["summary"]["true"]["paired"]==177 and wings["summary"]["false"]["paired"]==116
            and all(flag["excludeCentralColumns"]["p90Absolute"][metric]<
                    flag["symmetricCommon"]["p90Absolute"][metric] for metric in ("longOverFive","longOverBrief")),
            "Directional long exposure endpoint")
    require(controls["summary"]["cleanLong"]["paired"]==545
            and sum(group["n"] for group in controls["matched"].values())==13
            and all(group["p90"]["excludeColumns"]>group["p90"]["symmetricCommon"]
                    for group in controls["summary"].values()), "Short exposure controls")
    return dict(background=dict(m20MadImproved=19,m20ReferencePairs=27,
                                m20MedianMad=r["summary"]["medianMad"],
                                m20UnmaskedMedianMad=r["summary"]["medianUnmaskedHuberMad"],
                                improvedP90AgainstConstant=spatial,robustConstantArmsPassingJoint=0),
                adcWings=dict(triplesPaired=293,intactControlsPaired=545,amplitudePositionMatched=13,
                              flagged4096P90=flag["excludeCentralColumns"]["p90Absolute"]),
                nativeExecutions=0,scientificClosures=0)


def main(root, output):
    manifest, pins, content = load(root)
    k_raw = content["v382/conoscenza-v382.json"]
    r_raw = content["v382/rendiconto-v382.json"]
    require((sha(k_raw),sha(r_raw))==PARENT, "Parent file pins")
    k, r = json.loads(k_raw),json.loads(r_raw)
    require(k["schema"]=="BKL046_KNOWLEDGE_INCREMENT_V382" and r["schema"]=="BKL046_RESIDUAL_LEDGER_V382"
            and r["knowledgeSha256"]==sha(k_raw) and r["coverage"]==COVERAGE
            and not r["completeGithubTransferVerified"] and not k["finalKnowledgeAccepted"]
            and not r["finalKnowledgeAccepted"], "Parent state")
    require(len(r["axes"])==25 and all(x["open"] for x in r["axes"])
            and len(r["ownerCriteria"])==19 and all(x["status"]=="NOT_YET_SATISFIED" for x in r["ownerCriteria"]),
            "Inherited open rows")
    notes = {
        "DIFFUSE_BACKGROUND/1": "Observed M20 contrast repeatability varies across VPHAS masks. Orion and Cygnus show field-dependent spatial-term benefit beyond a zero-sum constant. Robust constants fail the joint faint-signal/baseline criterion in the tested fields.",
        "DIFFUSE_BACKGROUND/3": "No general protection claim follows from the tested constant or VPHAS controls. Real signed contrasts, held-sector dispersion, and absolute background remain separate endpoints.",
        "SATURATION_BLEND/1": "NGC6341 directional wing selection changes both long-to-short and intact short-to-short comparisons. The small brightness/location matched cohort cannot isolate physical detector response.",
        "SATURATION_BLEND/4": "Directional wing recovery improves selected P90 endpoints for bit 4096 but remains far from stable in all references. Native and absolute flux validation remain open.",
    }
    axes = [dict(row,additionalEvidenceV383=dict(note=notes[row["id"]],statusChanged=False))
            if row["id"] in notes else row for row in r["axes"]]
    require({row["id"] for row in axes if "additionalEvidenceV383" in row}==notes.keys(),"Science-axis binding")
    evidence = dict(science=science(content),
                    sourceManifestSha256=PIN, parentArchive=manifest["parentArchive"],
                    sourceInterval=dict(base=manifest["base"],head=manifest["head"],commits=5),
                    publishedFilesVerified=len(pins)-2,pairedArchivesVerified=5,nativeExecutions=0)
    knowledge = dict(k,schema="BKL046_KNOWLEDGE_INCREMENT_V383",baseVersion=382,parentSha256=sha(k_raw),incrementV383=evidence)
    data = encode(knowledge)
    ledger = dict(r,schema="BKL046_RESIDUAL_LEDGER_V383",knowledgeSha256=sha(data),
                  previousLedgerSha256=sha(r_raw),axes=axes,reconciliationV383=evidence)
    for key in r.keys()-{"schema","knowledgeSha256","previousLedgerSha256","axes"}:
        require(ledger[key]==r[key],key)
    for old,new in zip(r["axes"],axes,strict=True):
        require({key:value for key,value in new.items() if key!="additionalEvidenceV383"}==old,old["id"])
    for key in k.keys()-{"schema","baseVersion","parentSha256"}:
        require(knowledge[key]==k[key],key)
    output.mkdir()
    (output/"conoscenza-v383.json").write_bytes(data)
    (output/"rendiconto-v383.json").write_bytes(encode(ledger))


if __name__ == "__main__":
    main(*(Path(value) for value in sys.argv[1:]))
