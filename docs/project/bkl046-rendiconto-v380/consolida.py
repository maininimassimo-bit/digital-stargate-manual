"""Reconcile five matched science packages without changing residual dispositions."""
from hashlib import sha1,sha256
import json
from pathlib import Path
from gzip import decompress
from math import isclose
import sys

PIN = "5e5cbb1a54256a201af342dca61a81c730fa8c2063c3dbdffdbc68063170e583"
PARENT = ("b5fc7e3d72af7500ca750d39bbf63a618e9bf16e04bbd696bfce3752999e01f5",
          "c36e8b46580b94b6379d2ca4529b1c14d7bca9e55a0970dba350fb40261753dd")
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
    require(len(pins)==22 and len(lineage)==5 and len(manifest["archives"])==5, "Frozen scope")
    require(lineage[0]["parent"]==manifest["base"] and lineage[-1]["commit"]==manifest["head"]
            and all(a["commit"]==b["parent"] for a,b in zip(lineage,lineage[1:])), "Lineage")
    archives = {entry["file"]:entry for entry in manifest["archives"]}
    require(len(archives)==5 and all(entry["copies"]==["H","K"] for entry in archives.values()), "Custody scope")
    require(all(pins[path]["members"] and archives[pins[path]["archive"]]["commit"]==pins[path]["commit"]
                for path in pins if not path.startswith("v379/")), "Archive verification")
    require(all(pins[path]["members"] and pins[path]["archive"]==manifest["parentArchive"]["file"]
                for path in pins if path.startswith("v379/")), "Parent archive verification")
    return manifest, pins, content


SUFFIX = "-20261209/"


def report(content, stem, leaf="riscontro.json"):
    return json.loads(content[stem+SUFFIX+leaf])


def science(data):
    spatial = report(data, "acs-ngc288-transition-known-source-injection")
    mask_prefix = "acs-ngc288-transition-mask-alignment" + SUFFIX
    mask = json.loads(data[mask_prefix+"sintesi.json"])
    packed = data[mask_prefix+"riscontro.json.gz"]
    raw = decompress(packed)
    require((len(packed),sha(packed),len(raw),sha(raw)) ==
            (mask["compressedBytes"],mask["compressedSha256"],mask["fullReportBytes"],mask["reportSha256"]),
            "Reconstructed raw mask report")
    require(json.loads(raw)["summary"] == mask["summary"], "Mask summary differs")
    seq = ("direct","gaia","wing","reference")
    transition, outside = (spatial["summary"][x] for x in ("transition","exterior"))
    def counts(group):
        return [group["recovery"]["16"][x]["recovered"] for x in seq]
    require(spatial["injectsIntoAlreadyRecomposedImages"] and spatial["priorReproduced"]
            and mask["injectedBeforeFrozenBlend"] and not mask["physicalDetectorModel"]
            and mask["priorReproduced"] and transition["cleanSites"]==320 and outside["cleanSites"]==312
            and counts(transition)==[2,4,4,8] and counts(outside)==[304,304,304,308],
            "Paired transition and exterior scopes")
    trans = mask["summary"]["transition"]
    require(trans["maskOverlapOver1Pct"]==302 and trans["clean"]==320, "Transition overlap")
    bracket = sorted(row["detections"]["64"]["gaia"] for row in trans["arms"].values())
    require([bracket[0],bracket[-1]]==[6,14], "Gaia detection bracket")

    muse=report(data,"30dor-muse-blue-sideband-nii-control")
    cores=report(data,"30dor-compact-line-cores-new-apertures")
    eq=report(data,"30dor-demcels-eq6-compact-injection","esito.json")
    require(muse["priorLineReportByteReproduced"] and not muse["physicalLineIdentified"]
            and not muse["interInstrumentCalibration"] and len(muse["results"])==24,
            "MUSE replay scope")
    sensitivity={}
    for name in sorted({row["blue"] for row in muse["results"]}):
        rows=[row for row in muse["results"] if row["blue"]==name]
        flux=[v for row in rows for v in row["signedHalphaContrast"]]
        require(len(rows)==8 and all(row["status"]=="MEASURED" for row in rows)
                and len(flux)==16 and min(flux)>0, "Signed support: "+name)
        sensitivity[name]=max(abs(v) for row in rows for v in row["signedRelativeChangePct"])
    require(isclose(sensitivity["lowerBlue"],.416909,abs_tol=1e-6), "MUSE sensitivity")
    require(cores["distinctApertures"]==2 and cores["originalFitReused"] and cores["oldRosterExcluded"]
            and not cores["commonPSFQualified"]
            and sum(x["acceptedAll"] for x in cores["summary"].values())==0, "Core scope")
    appearances=sum(x["candidates"] for x in cores["summary"].values())
    require(appearances==15, "Core appearances")
    require(eq["baselineReplayed"] and len(eq["rows"])==16, "Equation scope")
    reversal=[]
    for row in eq["rows"]:
        pair=row["ratioToLineOnly"]
        for key in ("mean","median"):
            require(isclose(pair["flatContinuum"][key],1.,abs_tol=1e-10)
                    and isclose(pair["rBrighter10pct"][key],.7855072463768,abs_tol=1e-10),
                    "Amplitude controls")
        if pair["rBroader"]["mean"]<0:
            reversal.append(row)
    require(len(reversal)==8 and all(row["radius"]==5 and
            row["apertureProfileFraction"]["1.2"]<.2 for row in reversal), "Masked response")
    require(all(x["nativeExecutions"]==0 and x["scientificClosures"]==0
                for x in (spatial,mask,muse,cores,eq)), "Scientific status")
    return dict(ngc288=dict(transition=counts(transition), exterior=counts(outside), armOrder=seq,
                            transitionMaskOverlapSites=302, preBlendGaiaRange=[bracket[0],bracket[-1]]),
                doradus=dict(museMaxPercentChange=sensitivity, candidateAppearances=appearances,
                             commonPSFQualified=False, eq6Contexts=16, rBroadReversed=8),
                nativeExecutions=0, scientificClosures=0)


def main(root, output):
    manifest, pins, content = load(root)
    k_raw = content["v379/conoscenza-v379.json"]
    r_raw = content["v379/rendiconto-v379.json"]
    require((sha(k_raw),sha(r_raw))==PARENT, "Parent file pins")
    k, r = json.loads(k_raw),json.loads(r_raw)
    require(k["schema"]=="BKL046_KNOWLEDGE_INCREMENT_V379" and r["schema"]=="BKL046_RESIDUAL_LEDGER_V379"
            and r["knowledgeSha256"]==sha(k_raw) and r["coverage"]==COVERAGE
            and not r["completeGithubTransferVerified"] and not k["finalKnowledgeAccepted"]
            and not r["finalKnowledgeAccepted"], "Parent state")
    require(len(r["axes"])==25 and all(x["open"] for x in r["axes"])
            and len(r["ownerCriteria"])==19 and all(x["status"]=="NOT_YET_SATISFIED" for x in r["ownerCriteria"]),
            "Inherited open rows")
    notes = {
        "SATURATION_BLEND/4": "NGC288 injected source recovery varies by support and donor alignment under the frozen mask. Real detector recovery and representative false-structure rates remain open.",
        "FILTER_COLOR/2": "30 Doradus line contrast remains positive under tested MUSE sidebands. Compact profiles injected into sampled DeMCELS operands show a conditional sign reversal on a masked support. Hardware response, common PSF and native validation remain open.",
    }
    axes = [dict(row,additionalEvidenceV380=dict(note=notes[row["id"]],statusChanged=False))
            if row["id"] in notes else row for row in r["axes"]]
    require({row["id"] for row in axes if "additionalEvidenceV380" in row}==notes.keys(),"Science-axis binding")
    evidence = dict(science=science(content),
                    sourceManifestSha256=PIN, parentArchive=manifest["parentArchive"],
                    sourceInterval=dict(base=manifest["base"],head=manifest["head"],commits=5),
                    publishedFilesVerified=len(pins)-2,pairedArchivesVerified=5,nativeExecutions=0)
    knowledge = dict(k,schema="BKL046_KNOWLEDGE_INCREMENT_V380",baseVersion=379,parentSha256=sha(k_raw),incrementV380=evidence)
    data = encode(knowledge)
    ledger = dict(r,schema="BKL046_RESIDUAL_LEDGER_V380",knowledgeSha256=sha(data),
                  previousLedgerSha256=sha(r_raw),axes=axes,reconciliationV380=evidence)
    for key in r.keys()-{"schema","knowledgeSha256","previousLedgerSha256","axes"}:
        require(ledger[key]==r[key],key)
    for old,new in zip(r["axes"],axes,strict=True):
        require({key:value for key,value in new.items() if key!="additionalEvidenceV380"}==old,old["id"])
    for key in k.keys()-{"schema","baseVersion","parentSha256"}:
        require(knowledge[key]==k[key],key)
    output.mkdir()
    (output/"conoscenza-v380.json").write_bytes(data)
    (output/"rendiconto-v380.json").write_bytes(encode(ledger))


if __name__ == "__main__":
    main(*(Path(value) for value in sys.argv[1:]))
