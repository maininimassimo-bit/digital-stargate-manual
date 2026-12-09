"""Consolidate v376 without promoting incomplete cross-field or launcher results."""
from hashlib import sha1,sha256
import json
from pathlib import Path
from statistics import median
import sys

PIN = "1284c076acd8ac44f36aaedd954c51c7a5858bd544a4a38f4d58fd47feb01dd8"
PARENT = ("dc49713ae0c632690927dcb9218e4b1f57a110c2196de349289918a7a820b02c",
          "c5153b3230745e17175b26f44d7749c05cdf3c34a67e6caf6430d7bafd51c8b7")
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
                for path in pins if not path.startswith("v375/")), "Archive verification")
    require(all(pins[path]["members"] and pins[path]["archive"]==manifest["parentArchive"]["file"]
                for path in pins if path.startswith("v375/")), "Parent archive verification")
    return manifest, pins, content


SUFFIX = "-20261209/"
JULY15 = "20180715425949"
VISITS = ["20180701398715",JULY15,"20180730366562","20180814427847"]


def report(content, stem, leaf="riscontro.json"):
    return json.loads(content[stem+SUFFIX+leaf])


def science(data):
    fourth = "ztf-cygnus-four-exact-visit-psf-transfer"
    four = report(data,fourth)
    protocol = report(data,fourth,"protocollo.json")
    psf = data[fourth+SUFFIX+"ztf_20180715425949_000768_zr_c02_o_q4_sciimgdaopsfcent.fits"]
    require(four["visits"]==VISITS==protocol["testedVisits"]
            and sha(psf)==protocol["fourthPsfSha256"] and psf.startswith(b"SIMPLE  ")
            and len(psf)==5760 and four["july15PsfFwhm"]==1.3935
            and four["fourVisitInputSupportVerified"] and four["fourthVisitTested"]
            and four["pairStatusCounts"]=={"OK":252} and four["completePairCount"]==four["sourcePairs"]==21
            and four["retainedIsolatedControls"]==59, "Exact four-visit experiment")
    strata = report(data,fourth,"riscontro-strati.json")
    require(strata["fourthVisitTested"] and strata["visits"]==VISITS
            and sorted(strata["pairCountsByStratum"].values())==[5,6,10,21], "Frozen strata")
    all_pairs = next(r["combinedByPair"] for r in strata["comparisons"] if r["width"]==.9 and r["stratum"]=="allPairs")
    require(all_pairs["transferVsCommon"]["improvedEveryVisit"]==20
            and all_pairs["transferVsNominalWidth"]["improved"]==16, "Paired improvement counts")
    dao = report(data,"ztf-cygnus-daophot-exact-control-photometry")
    original = dao["modelSummaries"]["IRSA_FITS"]["pairs"]["medianOfFoldMedianAbsoluteResidual"]
    alternative = dao["modelSummaries"]["GAUSSIAN_PLUS_LOOKUP"]["pairs"]["medianOfFoldMedianAbsoluteResidual"]
    shape = report(data,"ztf-cygnus-daophot-exact-central-control")
    require(not shape["reconstructionVerified"] and not dao["july15Substituted"]
            and alternative["contrast"]>original["contrast"] and alternative["jointStampRmsDn"]>original["jointStampRmsDn"],
            "DAOPHOT negative control")
    orion_prefix = "ztf-orion-original-cutout-corners"
    orion = report(data,orion_prefix)
    oracle = report(data,orion_prefix,"acquisizione.json")
    catalog = data[orion_prefix+SUFFIX+"ps1-quadrante.csv"]
    cross = report(data,"ztf-orion-four-visit-differential-zero-transfer")
    require(sha(catalog)==oracle["catalogSha256"] and oracle["countResponse"]["data"]==[[14179]]
            and oracle["rows"]==14179 and oracle["exactPriorRows"]==6509 and orion["completePairs"]==15
            and [r["completePairs"] for r in orion["bySeparation"]]==[1,4,10] and not orion["fullTransferSupport"]
            and cross["originalCalibrationReproduced"] and not cross["orionTransferSupportMet"]
            and cross["orionSeparationCounts"]==[1,4,10], "Orion support and provenance")
    field_rows = cross["crossFieldDescriptive"]
    width = {row["field"]:row for row in field_rows if row["width"]==.9}
    require({k:v["pairVisitWinsVsNominal"] for k,v in width.items()}=={"Cygnus":4,"Orion":1}
            and all(row["pairVisitWinsVsCommon"]==4 for row in width.values()), "Cross-field descriptive result")
    require(not four["absoluteFluxValidated"] and all(not row["crossFieldValidated"] for row in (four,strata,orion,cross))
            and all(row["scientificClosures"]==row["nativeExecutions"]==0 for row in (four,strata,shape,dao,orion,cross)),
            "No readiness promotion")
    return dict(cygnus=dict(exactVisits=four["visits"], fourthVisitSource=protocol["fourthSource"],
                            fourthVisitInputSha256=sha(psf), fourthVisitFwhm=four["july15PsfFwhm"],
                            fitCount=252, completePairs=21, isolatedControls=59, pairedWidth09=all_pairs,
                            withinFieldComparisonCompleted=True),
                alternativePsfControl=dict(reconstructionReproduced=False, archivedRmsDn=original["jointStampRmsDn"],
                                           reconstructedRmsDn=alternative["jointStampRmsDn"],
                                           archivedContrastMag=original["contrast"], reconstructedContrastMag=alternative["contrast"]),
                orion=dict(catalogRows=14179, retainedEarlierRows=6509, completePairs=15,
                           thresholdMet=False, pairsBySeparation=[1,4,10]),
                fieldComparison=field_rows, absoluteFluxValidated=False, crossFieldValidated=False,
                scientificClosures=0,nativeExecutions=0)


def launcher(data):
    leaves = ("r18-r2-detached-child-desktop-attestation","r18-r2-retained-broker-runtime",
              "r18-r2-private-station-disconnected-preflight-v2")
    for folder in leaves:
        a = data[folder+SUFFIX+"ARB-tecnica.json"]
        arb, rq = json.loads(a), report(data,folder,"RQ-tecnica.json")
        decision = "APPROVED_TECHNICAL_PREFLIGHT_ONLY" if "preflight" in folder else "APPROVED_TECHNICAL"
        require([arb["role"],rq["role"]]==["ARB","RQ"] and arb["reviewer"]!=rq["reviewer"]
                and rq["arbTechnicalSha256"].lower()==sha(a) and [arb["decision"],rq["decision"]]==[decision]*2
                and all(x["fixtureOnly"] and not x["productionQualified"] for x in (arb,rq)), folder)
    child = report(data,leaves[0])
    custody = report(data,leaves[1])
    preflight = report(data,leaves[2],"preflight.json")
    simulated = report(data,leaves[2],"riscontro-simulato.json")
    require([r["result"]["userObjectsVerified"] for r in child["records"]]==[True,True,False,False]
            and custody["runtimeFiles"]==781 and custody["installedDirectoryAccess"]["checked"]==58
            and custody["runtimeBeforeAfterMatched"] and custody["directoryFixture"]["childCreationByPathSucceeded"]
            and preflight["connectionState"]==4 and not preflight["elevationRequested"] and not preflight["separateStationTested"]
            and simulated["simulationOnly"] and simulated["broker"]["exactBrokerExitObservedBeforeClose"]
            and all(not x["productionQualified"] and x["nativeExecutions"]==0 for x in (child,custody,preflight,simulated)),
            "No elevated validation")
    return dict(ordinaryChildDesktopEvidence=True, restrictedChildDesktopEvidence=False,
                runtimeFilesVerified=781, elevatedBranchTested=False, separateStationTested=False,
                auditedTechnicalPackages=len(leaves), nativeExecutions=0, productionQualified=False)


def main(root, output):
    manifest, pins, content = load(root)
    k_raw = content["v375/conoscenza-v375.json"]
    r_raw = content["v375/rendiconto-v375.json"]
    require((sha(k_raw),sha(r_raw))==PARENT, "Parent file pins")
    k, r = json.loads(k_raw),json.loads(r_raw)
    require(k["schema"]=="BKL046_KNOWLEDGE_INCREMENT_V375" and r["schema"]=="BKL046_RESIDUAL_LEDGER_V375"
            and r["knowledgeSha256"]==sha(k_raw) and r["coverage"]==COVERAGE
            and not r["completeGithubTransferVerified"] and not k["finalKnowledgeAccepted"]
            and not r["finalKnowledgeAccepted"], "Parent state")
    require(len(r["axes"])==25 and all(x["open"] for x in r["axes"])
            and len(r["ownerCriteria"])==19 and all(x["status"]=="NOT_YET_SATISFIED" for x in r["ownerCriteria"]),
            "Inherited open rows")
    notes = dict(note="All four planned Cygnus visits now have an exact central PSF and the matched internal comparison completed. Width 0.9 wins versus common zero on four visits and versus nominal on four. Orion has only one tight pair and width 0.9 wins versus nominal on one of four visits. Absolute flux and cross-field validation are still open.", statusChanged=False)
    axes = [dict(row,additionalEvidenceV376=notes) if row["id"]=="PSF_PIXEL/4" else row for row in r["axes"]]
    require(sum("additionalEvidenceV376" in row for row in axes)==1,"Science-axis binding")
    evidence = dict(science=science(content), launcherQualification=launcher(content),
                    sourceManifestSha256=PIN, parentArchive=manifest["parentArchive"],
                    sourceInterval=dict(base=manifest["base"],head=manifest["head"],commits=11),
                    publishedFilesVerified=len(pins)-2,pairedArchivesVerified=11,nativeExecutions=0)
    knowledge = dict(k,schema="BKL046_KNOWLEDGE_INCREMENT_V376",baseVersion=375,parentSha256=sha(k_raw),incrementV376=evidence)
    data = encode(knowledge)
    ledger = dict(r,schema="BKL046_RESIDUAL_LEDGER_V376",knowledgeSha256=sha(data),
                  previousLedgerSha256=sha(r_raw),axes=axes,reconciliationV376=evidence)
    for key in r.keys()-{"schema","knowledgeSha256","previousLedgerSha256","axes"}:
        require(ledger[key]==r[key],key)
    for old,new in zip(r["axes"],axes,strict=True):
        require({key:value for key,value in new.items() if key!="additionalEvidenceV376"}==old,old["id"])
    for key in k.keys()-{"schema","baseVersion","parentSha256"}:
        require(knowledge[key]==k[key],key)
    output.mkdir()
    (output/"conoscenza-v376.json").write_bytes(data)
    (output/"rendiconto-v376.json").write_bytes(encode(ledger))


if __name__ == "__main__":
    main(*(Path(value) for value in sys.argv[1:]))
