"""Consolidate v367 with exact source custody and explicit open acceptance criteria."""
from collections import Counter
from hashlib import sha1,sha256
import json
from pathlib import Path
import sys

PIN = "803901cf6540488f175d9375370488797ed85f2adbc2a77905272ba5a4fc66fe"
PARENT = ("7b83d2a6ff7644704e9f1d67124a105f29fa7c0e0a205277bf29833efa19d4b3",
          "50fb77345511da0b81156b138a87e4ac20fbc19ce2057aafc7187dd41f136c13")
GATE_FLAGS = ("canonicalRegistryAccessed", "admissionRequested", "pixInsightStarted")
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
    require(len(pins)==62 and len(lineage)==9 and len(manifest["archives"])==9, "Frozen scope")
    require(lineage[0]["parent"]==manifest["base"] and lineage[-1]["commit"]==manifest["head"]
            and all(a["commit"]==b["parent"] for a,b in zip(lineage,lineage[1:])), "Lineage")
    archives = {entry["file"]:entry for entry in manifest["archives"]}
    require(len(archives)==9 and all(entry["copies"]==["H","K"] for entry in archives.values()), "Custody scope")
    require(all(pins[path]["members"] and archives[pins[path]["archive"]]["commit"]==pins[path]["commit"]
                for path in pins if not path.startswith("v366/")), "Archive verification")
    return manifest, pins, content


def technical(content):
    result = {}
    for file in sorted(content):
        if not (file.startswith("r18-") and file.endswith("/riscontro.json")):
            continue
        folder = file.rsplit("/",1)[0]
        report = json.loads(content[file])
        require(all(report[key] is False for key in GATE_FLAGS), folder)
        require(not report.get("productionQualified",False), folder)
        arb_raw = content[folder+"/ARB-tecnica.json"]
        a,q = (json.loads(content[folder+"/"+leaf]) for leaf in ("ARB-tecnica.json","RQ-tecnica.json"))
        for role,doc in (("ARB",a),("RQ",q)):
            require(doc["role"]==role and doc["decision"].startswith("APPROVED_TECHNICAL"),folder+role)
            bindings = doc.get("files",doc.get("fileSha256"))
            require(bindings["riscontro.json"]==sha(content[file]),folder+role+" report")
            require(doc.get("independentReplayMatches",doc.get("independentReplayIdentical")) is True,folder+role)
            require(doc.get("productionQualified",doc.get("signedProductionAuthorization")) is False,folder+role)
            for leaf,digest in bindings.items():
                target = content.get(folder+"/"+leaf)
                if target is not None:
                    require(sha(target)==digest,folder+"/"+leaf)
        require(a["reviewer"]!=q["reviewer"] and q.get("arbTechnicalSha256",q.get("arbNoteSha256"))==sha(arb_raw),
                folder+" review order")
        cases = report.get("cases",report.get("results"))
        item = dict(cases=len(cases),reportSha256=sha(content[file]),arbSha256=sha(arb_raw),
                    rqSha256=sha(content[folder+"/RQ-tecnica.json"]))
        if "issuer-contention" in folder:
            require([(x["lockInherited"],x["signingInvocations"]) for x in cases]==[(True,1),(True,1),(False,2)]
                    and all(x["simultaneousRequest"]=="BUSY" for x in cases), folder)
            item.update(arbInvocationsWithInheritedLock=[1,1],arbInvocationsWithoutInheritedLock=2)
        elif "authenticated-intent" in folder:
            count = Counter(x["status"] for x in cases)
            require(report["alwaysHold"] and report["evidenceFilesUnchanged"] and
                    count=={"EVIDENCE_REJECTED":12,"INTENT_ABSENT":1,"RECEIPT_VERIFIED":1,"SIGNING_OUTCOME_UNCERTAIN":1},
                    folder)
            item.update(outcomes=dict(count),fixtureOnly=True)
        else:
            held, before, after, *negatives = cases
            for index, row in enumerate((before,after)):
                require(row["signerExitCode"]==74 and row["mode"]==("before-sign","after-sign")[index]
                        and row["recoveryRepeatedWithoutSigning"] and row["signingInvocations"]==index
                        and row["recovery"]=="SIGNING_OUTCOME_UNCERTAIN" and not row["receiptPublished"],folder)
            require(held["receiptPublished"] and held["contenderDuringGuardLoss"]=="BUSY"
                    and held["signingInvocations"]==1,folder)
            require(all(x["witnessRejected"] and not x["signingInvocations"] and x["noIntentPublished"]
                        and x["noRQReceiptPublished"] and x["arbReceiptPreserved"] for x in negatives),folder)
            item.update(negativeReasons=[x["reason"] for x in negatives],recoveryHoldsAfterCrash=True)
        result[folder] = item
    require(len(result)==6 and result["r18-r2-rq-ntfs-lock-path-20261209"]["negativeReasons"][-2:]==
            ["WITNESS_NAMED_FILE_ID_MISMATCH","WITNESS_LOCK_OBJECT_TYPE"],"R18 scope")
    return dict(banks=result,technicalReviews=12,productionTrustEstablished=False,
                productionSignedCustodyEstablished=False,nativeAdmissionRequested=False)


def science(content):
    folders = ("cfa-m8-m20-affine-radii-20261208","cfa-m8-m20-flux-recovery-radii-20261208")
    radius, flux = (json.loads(content[name+"/riscontro.json"]) for name in folders)
    require(all(x["historicalReportReproduced"] and x["nativeExecutions"]==x["scientificClosures"]==0
                for x in (radius,flux)) and radius["frames"]==14 and radius["registeredStars"]==53, "CFA scope")
    previous = {}
    for ch,result in radius["result"].items():
        require(len(result["starIds"])==result["commonStars"]=={"R":38,"G":53,"B":38}[ch],"CFA cohort")
        require(set(result["starIds"])==set(flux["starOrder"][ch]),"CFA matched cohort")
        for r, group in result["results"].items():
            for row in group:
                previous[ch,int(r),row["calibration"],row["geometry"]] = row["debayerMinusDirectPp"]
    count = Counter()
    seen = set()
    for row in flux["rows"]:
        key = tuple(row[k] for k in ("channel","radius","calibration","geometry"))
        joint = (*key,row["width"])
        require(joint not in seen and row["width"] in (.95,1.8) and row["repeatabilityDifferencePp"]==previous[key]
                and row["debayerP90"]-row["directP90"]==row["recoveryDifferencePp"]
                and row["directionsAgree"]==(row["recoveryDifferencePp"]*previous[key]>0), "CFA recovery row")
        seen.add(joint)
        count["directErrorP90Lower"] += row["recoveryDifferencePp"]>0
        count["directionsAgree"] += row["directionsAgree"]
    require(len(previous)==54 and len(seen)==108 and count=={"directErrorP90Lower":106,"directionsAgree":62},
            "CFA summary")
    ia = json.loads(content["ia-held-photometric-units-20261208/prima/sintesi.json"])
    require(ia["paidProviderCalls"]==ia["independentConfirmatoryUnits"]==ia["nativeExecutions"]==ia["scientificClosures"]==0
            and ia["localInferenceCalls"]==72 and ia["pairedInferenceComparisons"]==36 and
            ia["byArm"]["typed"]["decidableAbstentions"]==36 and
            ia["byArm"]["normalized"]["decidableAbstentions"]==35 and ia["byArm"]["normalized"]["decidableErrors"]==1,
            "IA measured scope")
    return dict(cfa=dict(frames=14, commonStars={ch:len(ids) for ch,ids in flux["starOrder"].items()},
                         archivableConfigurations=108, directLowerRecoveryErrorP90=106,
                         repeatabilityAndRecoveryDirectionsAgree=62, injectedWidths=[.95,1.8],
                         apertures=[4,6,8], absoluteCalibrationQualified=False),
                ia=dict(localInferenceCalls=72,paired=36,decidableAbstentionsTyped=36,
                        decidableAbstentionsNormalized=35,normalizedErrors=1,guardedRequests=18,
                        independentConfirmatoryUnits=0), nativeExecutions=0, scientificClosures=0)


def main(root, output):
    manifest, pins, content = load(root)
    k_raw = content["v366/conoscenza-v366.json"]
    r_raw = content["v366/rendiconto-v366.json"]
    require((sha(k_raw),sha(r_raw))==PARENT,"v366 file pins")
    k,r = json.loads(k_raw),json.loads(r_raw)
    require(k["schema"]=="BKL046_KNOWLEDGE_INCREMENT_V366" and r["schema"]=="BKL046_RESIDUAL_LEDGER_V366"
            and r["knowledgeSha256"]==sha(k_raw) and r["coverage"]==COVERAGE
            and not r["completeGithubTransferVerified"] and not r["finalKnowledgeAccepted"],"v366 state")
    require(len(r["axes"])==25 and all(x["open"] for x in r["axes"])
            and len(r["ownerCriteria"])==19 and all(x["status"]=="NOT_YET_SATISFIED" for x in r["ownerCriteria"]),
            "Inherited open rows")
    notes = {
        "CFA_DITHER_DRIZZLE/4": dict(evidence="cfa", note="Matched three registration cases and radii on 14 archived RGGB exposures. Independent fields, native executions and uncertainty remain."),
        "PSF_PIXEL/1": dict(evidence="cfa", note="Gaussian sigma 0.95 and 1.80 at matched apertures. Independent empirical profiles and Moffat comparisons remain."),
        "VERSION_BACKEND/2": dict(evidence="ia", note="Same pinned local model and paired varying input representation. The experiment contains no independent confirmatory unit."),
        "VERSION_BACKEND/3": dict(evidence="ia", note="Replicated labels across three seeds on the fixed selected tasks. External validation of abstention and decisions remains."),
    }
    axes = []
    for row in r["axes"]:
        note = notes.get(row["id"])
        axes.append(dict(row,additionalEvidenceV367=dict(note,statusChanged=False)) if note else row)
    require(sum("additionalEvidenceV367" in row for row in axes)==len(notes),"Source-to-axis binding")
    evidence = dict(technical=technical(content), science=science(content), sourceManifestSha256=PIN,
                    sourceInterval=dict(base=manifest["base"],head=manifest["head"],commits=9),
                    publishedFilesVerified=len(pins)-2, pairedArchivesVerified=9, axes=list(notes))
    knowledge = dict(k,schema="BKL046_KNOWLEDGE_INCREMENT_V367",baseVersion=366,parentSha256=sha(k_raw),
                     incrementV367=evidence)
    data = encode(knowledge)
    ledger = dict(r,schema="BKL046_RESIDUAL_LEDGER_V367",knowledgeSha256=sha(data),
                  previousLedgerSha256=sha(r_raw),axes=axes,reconciliationV367=evidence)
    for key in r.keys()-{"schema","knowledgeSha256","previousLedgerSha256","axes"}:
        require(ledger[key]==r[key],key)
    for old,new in zip(r["axes"],axes,strict=True):
        require({key:value for key,value in new.items() if key!="additionalEvidenceV367"}==old,old["id"])
    for key in k.keys()-{"schema","baseVersion","parentSha256"}:
        require(knowledge[key]==k[key],key)
    output.mkdir()
    (output/"conoscenza-v367.json").write_bytes(data)
    (output/"rendiconto-v367.json").write_bytes(encode(ledger))


if __name__=="__main__":
    main(*(Path(value) for value in sys.argv[1:]))
