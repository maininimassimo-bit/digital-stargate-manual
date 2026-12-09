"""Reconcile eleven matched evidence packages without changing residual dispositions."""
from hashlib import sha1,sha256
import json
from pathlib import Path
import sys

PIN = "b21364b5a65d22eb7513a5973a3b65218d26316ed1e421e30b6661459195a2bb"
PARENT = ("70121c0e0242a8d253cc00a886190cb310e4f7d21865746b1b51c0de13767f17","d13bd6f121adf61761c14d0026c033936954025817827deceea929dfda9ef143")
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
    require(len(pins)==66 and len(lineage)==11 and len(manifest["archives"])==11, "Frozen scope")
    require(lineage[0]["parent"]==manifest["base"] and lineage[-1]["commit"]==manifest["head"]
            and all(a["commit"]==b["parent"] for a,b in zip(lineage,lineage[1:])), "Lineage")
    archives = {entry["file"]:entry for entry in manifest["archives"]}
    require(len(archives)==11 and all(entry["copies"]==["H","K"] for entry in archives.values()), "Custody scope")
    require(all(pins[path]["members"] and archives[pins[path]["archive"]]["commit"]==pins[path]["commit"]
                for path in pins if not path.startswith("v386/")), "Archive verification")
    require(all(pins[path]["members"] and pins[path]["archive"]==manifest["parentArchive"]["file"]
                for path in pins if path.startswith("v386/")), "Parent archive verification")
    return manifest, pins, content



SUFFIX = "-20261209/"
def record(files, folder, name="riscontro.json"):
    return json.loads(files[folder+SUFFIX+name])



def main(root, output):
    manifest, pins, files = load(root)
    k_raw, r_raw = (files["v386/"+name] for name in ("conoscenza-v386.json","rendiconto-v386.json"))
    require((sha(k_raw),sha(r_raw))==PARENT,"Parent file pins")
    k,r=json.loads(k_raw),json.loads(r_raw)
    require(k["schema"]=="BKL046_KNOWLEDGE_INCREMENT_V386" and r["schema"]=="BKL046_RESIDUAL_LEDGER_V386"
            and r["knowledgeSha256"]==sha(k_raw) and r["coverage"]==COVERAGE
            and not k["finalKnowledgeAccepted"] and not r["finalKnowledgeAccepted"]
            and not r["completeGithubTransferVerified"],"Parent state")
    require(len(r["axes"])==25 and all(row["open"] for row in r["axes"])
            and len(r["ownerCriteria"])==19 and all(row["status"]=="NOT_YET_SATISFIED" for row in r["ownerCriteria"]),
            "Inherited open rows")

    atlas=record(files,"mars-s08-m20-centered-continuous")
    shassa=record(files,"m20-shassa-centered-reference")
    pair=record(files,"m20-vphas-centered-pair")
    pair_quality=record(files,"m20-vphas-centered-confidence")
    morph=record(files,"m20-vphas-shassa-held-quadrants")
    guard=record(files,"m20-shassa-spatial-guard")
    three=record(files,"m20-vphas-centered-i-support")
    color=record(files,"m20-vphas-i-shassa-continuum-holdout")
    psf=record(files,"m20-vphas-triple-nominal-psf")
    matched=record(files,"m20-matched-support-psf-morphology")
    require(all(report["nativeExecutions"]==report["scientificClosures"]==0 for report in
                (atlas,shassa,pair,pair_quality,morph,guard,three,color,psf,matched)),"Evidence scope")
    gap=min(row["minimumGapLowerBoundDeg"] for row in atlas["bands"].values())
    require(atlas["tileCount"]==363 and atlas["entireOffsetSquareDisjoint"] and gap>2.35
            and not atlas["atlasPixelsDecoded"],"MARS geometry")
    ha_map=shassa["maps"]["153.fl.fits.gz"]["support"]["field"]
    require((ha_map["skySamples"],ha_map["uniqueNativePixels"])==(16641,400)
            and shassa["crossField"][".fl.fits.gz"]["field"]["skySamples"]==0
            and not shassa["continuumOrPassbandTransferQualified"],"SHASSA supports")
    require(pair["grids"]["field"]["pairFinite"]==pair_quality["groups"]["field"]["pairFinite"]
            and pair_quality["groups"]["field"]["pairWithFourNeighborsAtThreshold"]["90"]
                ==three["groups"]["field"]["pairByThreshold"]["90"]==11489
            and three["groups"]["field"]["tripleByThreshold"]["90"]==11315,"VPHAS common support")
    require(morph["thresholds"]["90"]["evaluatedFolds"]==6 and morph["thresholds"]["90"]["improvedFolds"]==5
            and guard["thresholds"]["90"]["3"]["evaluated"]==guard["thresholds"]["90"]["3"]["improved"]==5
            and guard["sameHeldoutCellsAtEveryRadius"],"Spatial comparisons")
    original=color["thresholds"]["90"]["byGuard"]["2"]
    require((original["evaluated"],original["i"]["improved"],original["shassaAfterI"]["improved"])==(6,6,6)
            and not color["absoluteContinuumQualified"],"Color scope")
    comparison=matched["thresholds"]["90"]
    require(psf["support"]["2.0"]["90"]["field"]["triple"]==10136
            and psf["support"]["3.0"]["90"]["field"]["triple"]==comparison["sharedGridSamples"]==9203
            and matched["identicalCellSetAndFolds"] and not matched["psfEquivalenceEstablished"]
            and not matched["physicalContinuumSeparated"],"Matched PSF scope")
    arms={arm:dict(cells=metrics["cells"],evaluated=metrics["byGuard"]["2"]["evaluated"],
                   contribution=metrics["byGuard"]["2"]["shassaAfterI"])
          for arm,metrics in comparison["arms"].items()}
    require(all(row["cells"]==160 and row["evaluated"]==3 for row in arms.values())
            and [arms[a]["contribution"]["improved"] for a in ("original","2arcsec","3arcsec")]==[2,3,3],
            "Matched test counts")

    tech="r18-r2-redispatch-consent"
    capability=record(files,tech)
    preflight=record(files,tech,"preflight.json")
    state=record(files,tech,"stato.json")
    arb=record(files,tech,"ARB-tecnica-redispatch.json")
    rq=record(files,tech,"RQ-tecnica-redispatch.json")
    arb_sha=sha(files[tech+SUFFIX+"ARB-tecnica-redispatch.json"])
    require(rq["arbSha256"].lower()==arb_sha and arb["candidateSha256"]==rq["candidateSha256"]
            and arb["decision"]==rq["decision"]=="APPROVED_TECHNICAL_FOR_SINGLE_DIAGNOSTIC_REDISPATCH"
            and not arb["productionAuthority"] and not rq["productionAuthority"],"New dual review")
    require(capability["win32"]==5 and not capability["namedStationCreated"]
            and preflight["runtimeFilesHeld"]==781 and not preflight["elevationRequested"]
            and not state["r4ReservationPresent"] and state["pixInsightProcessCount"]==0
            and not state["windowsConsentRequested"],"Windows diagnostic scope")

    notes={
        "DIFFUSE_BACKGROUND/1":"MARS s08 is geometrically disjoint from the true 15 by 15 arcminute Trifid field in all five bands. SHASSA field 153 provides coarse morphology on 400 native pixels. No absolute broadband diffuse reference established.",
        "DIFFUSE_BACKGROUND/3":"On guarded held-out sectors, SHASSA reduces prediction error in five of five usable blocks on the Halpha/r pair at confidence 90. Sampled background is spatially correlated and these are relative morphology controls.",
        "FILTER_COLOR/4":"Adding i, then SHASSA, improves all six guarded three-band comparisons at confidence 90. Shared information and possible line emission in r prevent a physical continuum interpretation.",
        "FILTER_COLOR/3":"On shared support, the original and nominal 2 and 3 arcsec arms preserve 160 cells and identical folds. Their SHASSA-after-i improvements are 2/3, 3/3 and 3/3. Actual PSF equivalence remains unverified.",
        "PSF_PIXEL/3":"The nominal 2 and 3 arcsec kernels leave 10,136 and 9,203 common three-band points at confidence 90. Seeing from headers and Gaussian convolution do not verify PSF wings or empirical spatial variation.",
    }
    axes=[dict(row,additionalEvidenceV387=dict(note=notes[row["id"]],statusChanged=False))
          if row["id"] in notes else row for row in r["axes"]]
    require({row["id"] for row in axes if "additionalEvidenceV387" in row}==notes.keys(),"Science-axis binding")
    evidence=dict(sourceManifestSha256=PIN,parentArchive=manifest["parentArchive"],
                  sourceInterval=dict(base=manifest["base"],head=manifest["head"],commits=11),
                  publishedFilesVerified=len(pins)-2,pairedArchivesVerified=11,
                  centeredTrifid=dict(marsS08SeparationLowerBoundDeg=gap,shassaNativePixels=400,
                                     iConfidence90Common=11315,psfNominal2ArcsecCommon=10136,psfNominal3ArcsecCommon=9203,
                                     commonModelCells=160,commonModelArms=arms,
                                     absolutePhotometricReferenceQualified=False),
                  windowsDiagnostic=dict(capabilityWin32=capability["win32"],approvedSingleRedispatchFixtureOnly=True,
                                         normalConsentStillRequired=True,brokerNewlyStarted=False,
                                         previousStateObservation=state,productionAuthority=False,
                                         arbSha256=arb_sha,rqSha256=sha(files[tech+SUFFIX+"RQ-tecnica-redispatch.json"])),
                  nativeExecutions=0)
    knowledge=dict(k,schema="BKL046_KNOWLEDGE_INCREMENT_V387",baseVersion=386,
                   parentSha256=sha(k_raw),incrementV387=evidence)
    data=encode(knowledge)
    ledger=dict(r,schema="BKL046_RESIDUAL_LEDGER_V387",knowledgeSha256=sha(data),
                previousLedgerSha256=sha(r_raw),axes=axes,reconciliationV387=evidence)
    for key in r.keys()-{"schema","knowledgeSha256","previousLedgerSha256","axes"}:
        require(ledger[key]==r[key],key)
    for old,new in zip(r["axes"],axes,strict=True):
        require({key:value for key,value in new.items() if key!="additionalEvidenceV387"}==old,old["id"])
    for key in k.keys()-{"schema","baseVersion","parentSha256"}:
        require(knowledge[key]==k[key],key)
    output.mkdir()
    (output/"conoscenza-v387.json").write_bytes(data)
    (output/"rendiconto-v387.json").write_bytes(encode(ledger))


if __name__=="__main__":
    main(*(Path(value) for value in sys.argv[1:]))
