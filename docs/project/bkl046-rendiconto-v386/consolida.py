"""Reconcile nine matched science packages without changing residual dispositions."""
from hashlib import sha1,sha256
import json
from pathlib import Path
import sys

PIN = "f2bd01d3e01256bcd1c423994bc3dbd0154297a8ff60bd6d4793f11aab6dca3b"
PARENT = ("3a75aa22f5d4854ff571f0b9662523d335011c32e2a8f775fa21f49d089cc1f5","115a21f59ec716c84061f61356464bc07df3b2e47d967ef1c3cded4f8171633e")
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
    require(len(pins)==76 and len(lineage)==9 and len(manifest["archives"])==9, "Frozen scope")
    require(lineage[0]["parent"]==manifest["base"] and lineage[-1]["commit"]==manifest["head"]
            and all(a["commit"]==b["parent"] for a,b in zip(lineage,lineage[1:])), "Lineage")
    archives = {entry["file"]:entry for entry in manifest["archives"]}
    require(len(archives)==9 and all(entry["copies"]==["H","K"] for entry in archives.values()), "Custody scope")
    require(all(pins[path]["members"] and archives[pins[path]["archive"]]["commit"]==pins[path]["commit"]
                for path in pins if not path.startswith("v385/")), "Archive verification")
    require(all(pins[path]["members"] and pins[path]["archive"]==manifest["parentArchive"]["file"]
                for path in pins if path.startswith("v385/")), "Parent archive verification")
    return manifest, pins, content



SUFFIX = "-20261209/"
def record(files, folder, name="riscontro.json"):
    return json.loads(files[folder+SUFFIX+name])


def main(root, output):
    manifest, pins, files = load(root)
    k_raw, r_raw = (files["v385/"+name] for name in ("conoscenza-v385.json","rendiconto-v385.json"))
    require((sha(k_raw),sha(r_raw))==PARENT,"Parent file pins")
    k,r=json.loads(k_raw),json.loads(r_raw)
    require(k["schema"]=="BKL046_KNOWLEDGE_INCREMENT_V385" and r["schema"]=="BKL046_RESIDUAL_LEDGER_V385"
            and r["knowledgeSha256"]==sha(k_raw) and r["coverage"]==COVERAGE
            and not k["finalKnowledgeAccepted"] and not r["finalKnowledgeAccepted"]
            and not r["completeGithubTransferVerified"],"Parent state")
    require(len(r["axes"])==25 and all(row["open"] for row in r["axes"])
            and len(r["ownerCriteria"])==19 and all(row["status"]=="NOT_YET_SATISFIED" for row in r["ownerCriteria"]),
            "Inherited open rows")

    atlas=record(files,"mars-s08-orientation-build-1723")
    builds=record(files,"mars-s08-orientation-build-1723","protocollo-confronto.json")
    identity=record(files,"m20-ztf-catalog-position")
    old_dq=record(files,"m20-ztf-reference-detection-flags-redundancy","ridondanza-scienza-riscontro.json")
    pair=record(files,"m20-ztf-catalog-position","supporto-ztf-paired.json")
    epochs=record(files,"m20-ztf-two-epochs","riscontro-allineato.json")
    three=record(files,"m20-ztf-dq-detector")
    raw=record(files,"m20-decam-ztf-gap-coverage")
    cal=record(files,"m20-decam-instcal-dq")
    contrast=record(files,"m20-decam-cross-night-contrast")
    require(all(report["nativeExecutions"]==report["scientificClosures"]==0 for report in
                (atlas,identity,old_dq,pair,epochs,three,raw,cal,contrast)),"Evidence scope")
    require(atlas["fields"]["M20"]["fitsSha256"]==identity["currentTargetSha256"]==builds["fixedInputs"]["fieldPins"]["M20"]
            and not identity["catalogPositionInside"] and identity["residualReplayByteExact"]
            and atlas["fields"]["M20"]["grids"]["257"]["allBands"]==0
            and atlas["fields"]["Orion"]["grids"]["257"]["allBands"]==66049,"Frozen field and atlas binding")
    holes={key:old_dq["grids"][key]["holesAfterOptimisticUnion"] for key in ("0","64")}
    require(holes=={"0":22,"64":25} and not old_dq["absoluteDiffuseBackgroundVerified"]
            and all(row["centerIncluded"] and not any(row["coveredZtfResiduals"].values())
                    for row in identity["decamViews"]),"Original field coverage")
    require(pair["grids"]["450"]["finiteAndMaskAccepted"]==epochs["grids"]["450"]["firstVerified"]
            and epochs["secondScienceVerified"] and epochs["grids"]["450"]["combinedValid"]==16545
            and 16641-epochs["grids"]["450"]["combinedValid"]==three["mayJuneBothRejected"]
            and three["residualMaskTriples"]=={"256:256:256":40,"4096:4096:4096":54},"Centered field coverage")
    require(raw["atLeastOnePadded"]==raw["groups"]=={"brightHalo":54,"saturation":40}
            and cal["groups"]=={"halo":54,"saturation":40}
            and cal["atLeastTwoNightsGuard"]=={"halo":53,"saturation":30}
            and not raw["calibratedOrHaloFreeQualified"] and not cal["photometricTransferQualified"]
            and not contrast["photometricTransferQualified"],"DECam scope")
    require(contrast["groups"]["4096"]["pointsWithAnySignDisagreement"]==28
            and contrast["groups"]["4096"]["pointsWithPair"]==52
            and contrast["groups"]["256"]["pointsWithAnySignDisagreement"]==3
            and contrast["groups"]["256"]["pointsWithPair"]==19,"Cross-night contrast")
    require(builds["baseline"]["buildDeclaredInExistingPlan"]==1719 and builds["newBuild"]["build"]==1723
            and not builds["newBuild"]["installed"] and not builds["authorizesAdmission"],"Build evidence")

    observed=(root/"osservazione.json").read_bytes()
    require(sha(observed)=="a88db059c9de7c84c397a29858e59725157c8eb50c1e688af233338aabec4a99","Observation pin")
    live=json.loads(observed)
    require(live["host"]=="DSG-SHARED" and live["r4StateReadable"] and not live["r4ReservationPresent"]
            and not live["admissionRequestedByObservation"] and live["pixInsightProcessCount"]==0
            and not live["trustObservation"]["matches"] and live["trustObservation"]["subjectSha256"]==atlas["subjectSha256"],
            "Live evidence scope")

    notes={
        "DIFFUSE_BACKGROUND/1":"Prior named M20 cases remain tied to the exact off-center FITS. For the catalog center, three distinct ZTF exposures leave 94 common DQ exclusions; no absolute diffuse-background reference has been qualified.",
        "DIFFUSE_BACKGROUND/3":"On the catalog-centered M20 grid, at least one DECam InstCal exposure supplies 86 zero-DQ 6-by-6 patches out of 94. Local contrast changes sign in at least one cross-night pair at 28 of 52 comparable bright-halo points.",
        "SATURATION_BLEND/1":"Forty catalog-centered locations are flagged saturated in three ZTF exposures across two detectors. DECam InstCal supplies 33 zero-DQ 6-by-6 patches at those positions, 30 in at least two nights. Photometric recovery stays open.",
        "VERSION_BACKEND/1":"The proposed build and catalog comparison must hold the original exact FITS fixed. Its M20 label refers to an off-center field. Claims about the catalog-centered Trifid require a separate subject and reviewed protocol.",
    }
    axes=[dict(row,additionalEvidenceV386=dict(note=notes[row["id"]],statusChanged=False))
          if row["id"] in notes else row for row in r["axes"]]
    require({row["id"] for row in axes if "additionalEvidenceV386" in row}==notes.keys(),"Science-axis binding")
    evidence=dict(sourceManifestSha256=PIN,parentArchive=manifest["parentArchive"],
                  sourceInterval=dict(base=manifest["base"],head=manifest["head"],commits=9),
                  publishedFilesVerified=len(pins)-2,pairedArchivesVerified=9,
                  originalField=dict(fitsSha256=identity["currentTargetSha256"],catalogSeparationDeg=identity["centerDistanceDeg"],
                                     catalogPositionInside=False,remainingZtfGridHoles=holes,marsSampledAllBandCoverage=0),
                  catalogCenteredField=dict(coordinates=identity["catalogRaDecDeg"],samples=16641,
                                            ztfThreeEpochAllRejected=three["allThreeRejected"],
                                            ztfPersistentFlags=three["residualMaskTriples"],
                                            decamInstCalAtLeastOneGuard=cal["anyGuard"],
                                            decamInstCalAtLeastTwoNights=cal["atLeastTwoNightsGuard"],
                                            contrast=contrast["groups"],absoluteDiffuseBackgroundVerified=False),
                  nativeObservation=live,observedPixInsightBuildCompared=False,
                  comparisonBuildsProposed=[1719,1723],nativeExecutions=0)
    knowledge=dict(k,schema="BKL046_KNOWLEDGE_INCREMENT_V386",baseVersion=385,
                   parentSha256=sha(k_raw),incrementV386=evidence)
    data=encode(knowledge)
    ledger=dict(r,schema="BKL046_RESIDUAL_LEDGER_V386",knowledgeSha256=sha(data),
                previousLedgerSha256=sha(r_raw),axes=axes,reconciliationV386=evidence)
    for key in r.keys()-{"schema","knowledgeSha256","previousLedgerSha256","axes"}:
        require(ledger[key]==r[key],key)
    for old,new in zip(r["axes"],axes,strict=True):
        require({key:value for key,value in new.items() if key!="additionalEvidenceV386"}==old,old["id"])
    for key in k.keys()-{"schema","baseVersion","parentSha256"}:
        require(knowledge[key]==k[key],key)
    output.mkdir()
    (output/"conoscenza-v386.json").write_bytes(data)
    (output/"rendiconto-v386.json").write_bytes(encode(ledger))


if __name__=="__main__":
    main(*(Path(value) for value in sys.argv[1:]))
