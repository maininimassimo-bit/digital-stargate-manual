"""Consolidate v368 with exact source custody and explicit open acceptance criteria."""
from hashlib import sha1,sha256
import json
from pathlib import Path
import sys

PIN = "688aac6463691c6e9c1e0d6e30d7c7fa7582f4583316b055200f828bec3013fe"
PARENT = ("0dc681b1f663b0548be397e78072b9e1f072b3561659b5926f67e9bd9abc80d7",
          "9dfcb5d85363ae03e539b68a5499b2bfd831ed33316aa3df90aab47e2d7cb4cb")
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
    require(len(pins)==80 and len(lineage)==7 and len(manifest["archives"])==7, "Frozen scope")
    require(lineage[0]["parent"]==manifest["base"] and lineage[-1]["commit"]==manifest["head"]
            and all(a["commit"]==b["parent"] for a,b in zip(lineage,lineage[1:])), "Lineage")
    archives = {entry["file"]:entry for entry in manifest["archives"]}
    require(len(archives)==7 and all(entry["copies"]==["H","K"] for entry in archives.values()), "Custody scope")
    require(all(pins[path]["members"] and archives[pins[path]["archive"]]["commit"]==pins[path]["commit"]
                for path in pins if not path.startswith("v367/")), "Archive verification")
    return manifest, pins, content


def technical(content):
    result = {}
    counts = {"process-instance":11, "signed-custody":14, "durable-custody":17,
              "second-volume-recovery":21,"one-shot-permit":25}
    previous_modes=[]
    for stem,n in counts.items():
        folder="r18-r2-rq-"+stem+"-20261209/"
        raw=content[folder+"riscontro.json"]
        report=json.loads(raw)
        require(not report["productionQualified"] and report["ephemeralKeysOnly"]
                and all(report[key] is False for key in GATE_FLAGS),folder)
        a,q=(json.loads(content[folder+role+"-tecnica.json"]) for role in ("ARB","RQ"))
        for role,doc in (("ARB",a),("RQ",q)):
            require(doc["role"]==role and doc["decision"]=="APPROVED_TECHNICAL"
                    and doc["fixtureOnly"] and not doc["productionQualified"] and doc["independentReplayMatches"],folder+role)
            require(doc["files"]["riscontro.json"]==sha(raw),folder+" report integrity")
            for file,digest in doc["files"].items():
                require(sha(content[folder+file])==digest,folder+file)
        require(a["reviewer"]!=q["reviewer"] and q["arbTechnicalSha256"]==sha(content[folder+"ARB-tecnica.json"]),
                folder+" review order")
        cases=report["cases"]
        modes=[row["mode"] for row in cases]
        require(len(cases)==len(set(modes))==n and modes[:len(previous_modes)]==previous_modes,folder+" regression roster")
        previous_modes=modes
        item=dict(cases=n,reportSha256=sha(raw),arbSha256=sha(content[folder+"ARB-tecnica.json"]),
                  rqSha256=sha(content[folder+"RQ-tecnica.json"]))
        if stem in {"process-instance","signed-custody"}:
            reasons=[x["reason"] for x in cases[-3:]]
            expected=(["WITNESS_PARENT_CREATED_MISMATCH","RQ_LAUNCH_PID","RQ_LAUNCH_FRAME_LENGTH"]
                      if stem=="process-instance" else
                      ["RQ_LAUNCH_CUSTODIAN_SIGNATURE","RQ_LAUNCH_CUSTODIAN_SIGNATURE","RQ_LAUNCH_KERNEL_OR_CONTEXT_MISMATCH"])
            require(reasons==expected and all(x["noIntentPublished"] and x["noRQReceiptPublished"]
                    and x["signingInvocations"]==0 and x["arbReceiptPreserved"] for x in cases[-3:]),folder+" refusal")
            item.update(addedRefusals=reasons)
        elif stem=="durable-custody":
            require(all(x["custodyRejected"] and x["evidencePreserved"] and x["signingInvocations"]==1
                        and not x["retryAllowed"] and not x["receiptPublished"] for x in cases[-3:]),folder+" after-exit")
            der=json.loads(content[folder+"riscontro-der.json"])
            require(all(der[k] for k in ("nativeParserCanonicalizesAlias","strictVerifierRejectsAlias","canonicalKeyAccepted")),
                    folder+" DER test")
            item.update(damagedBundlesRefused=3,alternativeDERRejected=True)
        elif stem=="second-volume-recovery":
            require([x.get("stopPhase") for x in cases[-4:]]==["PRIMARY_MISSING",None,"ANCHOR_MISSING","ANCHOR"]
                    and cases[-3]["primaryRecordsAbsent"] and cases[-3]["anchorPreserved"]
                    and all(not x["retryAllowed"] and x["signingInvocations"]==1 for x in cases[-4:]),folder+" storage loss")
            item.update(distinctGuestVolumes=["O","C"],lossCasesHeld=4)
        else:
            require(cases[-4]["mode"]=="after-permit" and cases[-4]["permitSpent"] and cases[-4]["signerExitCode"]==74
                    and cases[-4]["signingInvocations"]==0 and not cases[-4]["retryAllowed"],folder+" interruption before intent")
            require(all(x["receiptPreviouslyPublished"] and x["bothCopiesAndReceiptAbsent"]
                        and x["signingInvocations"]==1 and not x["retryAllowed"] for x in cases[-3:])
                    and [x["stopPhase"] for x in cases[-3:]]==["PERMIT_SPENT","ANCHOR","ANCHOR"],folder+" exhausted permit")
            item.update(postPermitCrashSignatures=0,allLocalEvidenceLostHeld=3,sameObjectRollbackQualified=False)
        result[stem]=item
    return dict(banks=result,technicalReviews=10,productionTrustEstablished=False,
                productionSCMQualified=False,concurrentReaderQualified=False,powerLossQualified=False,
                sameObjectRollbackQualified=False,nativeAdmissionRequested=False)


def science(content):
    base="ic1805-gaussian-moffat-recovery-20261209/"
    transfer=json.loads(content[base+"riscontro.json"])
    audit=json.loads(content[base+"verifica.json"])
    require(transfer["realGaiaReportExact"] and {ch:len(ids) for ch,ids in transfer["cohort"].items()}=={"R":8,"G":11,"B":8}
            and transfer["crossFieldNominalGaussian"]==dict(cells=36,sameDirection=36), "IC1805 output scope")
    rows=transfer["rows"]
    require(len(rows)==audit["cellsVerified"]==216 and audit["configurationsVerified"]==54
            and audit["withinTolerance"] and audit["pythonStatisticsVerified"], "IC1805 numeric replay")
    require(all(x["directP90"]<x["debayerP90"] for x in rows) and
            sum(x["repeatabilityAndRecoveryAgree"] for x in rows)==132,"IC1805 direction")
    require(all(value==dict(cells=108,debayerLower=0,directLower=108,directionsAgree=66,tied=0)
                for value in transfer["summary"].values()),"profile grouping")
    empirical_root="m8-empirical-green-profile-20261209/"
    profile=json.loads(content[empirical_root+"profilo.json"])
    pairs=json.loads(content[empirical_root+"diagnosi.json"])["arms"]
    provenance=json.loads(content[empirical_root+"provenienza.json"])
    require(provenance["m8m20"]["camera"]=="ZWO ASI2600MC Pro" and provenance["m8m20"]["headerCount"]==15
            and provenance["ic1805"]["cameraExif"]=="Canon EOS 40D" and provenance["ic1805"]["lightCount"]==39,
            "camera correction")
    require(len(profile["trainedStars"])==27 and len(profile["trainedFrames"])==7 and profile["fitAssociations"]==189
            and len(profile["validationStars"])==26 and len(profile["validationFrames"])==7 and len(profile["validation"])==182
            and not set(profile["trainedStars"])&set(profile["validationStars"]) and
            not set(profile["trainedFrames"])&set(profile["validationFrames"]), "independent empirical split")
    require(all(profile["summary"]["empirical"][k]>max(profile["summary"][other][k]
                for other in ("gaussian","moffat")) for k in ("median","p90")), "empirical qualification")
    require([pairs[k]["binCounts"][0] for k in ("archived","recentered")]==[14,18]
            and all(x["status"]=="INSUFFICIENT_TRAINING_SUPPORT" and x["requiredPerBin"]==20
                    and x["trainAssociations"]==93 and x["candidateValidation"]==95 for x in pairs.values())
            and pairs["archived"]["acceptedShifts"]==pairs["recentered"]["acceptedShifts"], "centroid bank")
    require(all(x["nativeExecutions"]==x["scientificClosures"]==0 for x in (transfer,profile)), "scientific scope")
    return dict(ic1805=dict(commonStars={ch:len(ids) for ch,ids in transfer["cohort"].items()},
                           lowerRecoveryErrorDirectCfa=216,totalDependentCells=216,agreementWithRealRepeatability=132,
                           nominalGaussianCrossFieldConcordance=36,matchedMoffatIncluded=True),
                m8Empirical=dict(trainingStars=27,verificationStars=26,verificationAssociations=182,
                                 profiles=profile["summary"],centerDiagnosticSupport=[14,18],
                                 required=20,eligibleForTransfer=False),
                provenance=provenance,absoluteCalibrationQualified=False,nativeExecutions=0,scientificClosures=0)


def main(root, output):
    manifest, pins, content = load(root)
    k_raw = content["v367/conoscenza-v367.json"]
    r_raw = content["v367/rendiconto-v367.json"]
    require((sha(k_raw),sha(r_raw))==PARENT,"v367 file pins")
    k,r = json.loads(k_raw),json.loads(r_raw)
    require(k["schema"]=="BKL046_KNOWLEDGE_INCREMENT_V367" and r["schema"]=="BKL046_RESIDUAL_LEDGER_V367"
            and r["knowledgeSha256"]==sha(k_raw) and r["coverage"]==COVERAGE
            and not r["completeGithubTransferVerified"] and not r["finalKnowledgeAccepted"],"v367 state")
    require(len(r["axes"])==25 and all(x["open"] for x in r["axes"])
            and len(r["ownerCriteria"])==19 and all(x["status"]=="NOT_YET_SATISFIED" for x in r["ownerCriteria"]),
            "Inherited open rows")
    notes = {
        "CFA_DITHER_DRIZZLE/4": dict(evidence="ic1805", note="Gaussian direction transferred to one independent Canon field. The model-based transfer still lacks native measurements and absolute calibration."),
        "PSF_PIXEL/1": dict(evidence="ic1805 and m8Empirical", note="Matched Moffat arm on IC 1805. The disjoint M8-M20 empirical candidate scored worse than both parametric references and was withheld from transfer."),
    }
    axes = []
    for row in r["axes"]:
        note = notes.get(row["id"])
        axes.append(dict(row,additionalEvidenceV368=dict(note,statusChanged=False)) if note else row)
    require(sum("additionalEvidenceV368" in row for row in axes)==len(notes),"Source-to-axis binding")
    evidence = dict(technical=technical(content), science=science(content), sourceManifestSha256=PIN,
                    sourceInterval=dict(base=manifest["base"],head=manifest["head"],commits=7),
                    publishedFilesVerified=len(pins)-2, pairedArchivesVerified=7, axes=list(notes))
    knowledge = dict(k,schema="BKL046_KNOWLEDGE_INCREMENT_V368",baseVersion=367,parentSha256=sha(k_raw),
                     incrementV368=evidence)
    data = encode(knowledge)
    ledger = dict(r,schema="BKL046_RESIDUAL_LEDGER_V368",knowledgeSha256=sha(data),
                  previousLedgerSha256=sha(r_raw),axes=axes,reconciliationV368=evidence)
    for key in r.keys()-{"schema","knowledgeSha256","previousLedgerSha256","axes"}:
        require(ledger[key]==r[key],key)
    for old,new in zip(r["axes"],axes,strict=True):
        require({key:value for key,value in new.items() if key!="additionalEvidenceV368"}==old,old["id"])
    for key in k.keys()-{"schema","baseVersion","parentSha256"}:
        require(knowledge[key]==k[key],key)
    output.mkdir()
    (output/"conoscenza-v368.json").write_bytes(data)
    (output/"rendiconto-v368.json").write_bytes(encode(ledger))


if __name__=="__main__":
    main(*(Path(value) for value in sys.argv[1:]))
