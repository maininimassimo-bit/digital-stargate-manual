"""Reconcile current R4 replica evidence into v343 without promoting a scientific axis."""
from hashlib import sha1,sha256
import json
from pathlib import Path
import sys


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(data):
    return sha256(data).hexdigest()


def encode(value):
    return (json.dumps(value,ensure_ascii=False,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()


def sources(root):
    pins=json.loads((root/"fonti.json").read_bytes())
    raw={}
    for pin in pins:
        name=pin["name"]
        require(name not in raw and pin["file"]==name+".json","duplicate source")
        data=(root/"fonti"/pin["file"]).read_bytes()
        header=f"blob {len(data)}\0".encode()
        require((len(data),digest(data),sha1(header+data).hexdigest())==
                (pin["bytes"],pin["sha256"],pin["gitBlob"]),name)
        raw[name]=data
    require(set(raw)=={"knowledge","ledger","mars","r6","marker","r7release","r8subject","pipe","reader","stateBinding"},"source roster")
    return pins,raw,{name:json.loads(data) for name,data in raw.items()}


def custody(rows, raw):
    r6=rows["r6"]
    require(r6["descriptorRows"]==78 and r6["pythonModules"]==30 and len(r6["results"])==2 and
            r6["guardianJobFactoryFromActualCli"] and not r6["productionPolicyInstalled"],"R6 scope")
    for trial in r6["results"]:
        start=trial["start"]
        require(start["startSent"] and start["witnessOnly"] and start["permitVerifiedByWitness"] and
                start["originalHandleConsistent"] and start["originalExitCode"]==0 and
                start["reservationRetained"] and not start["releaseSent"],"R6 start")
    marker=rows["marker"]["results"]
    require(set(marker)=={"normal","replace_stage","interrupted_after_rename","interrupted_before_commit",
                         "lost_after_commit","forged_marker","marker_removed"} and
            marker["normal"]["isolatedReceiptBindsExactProof"] and
            all(row["authorizedByCustody"]==(key=="normal") for key,row in marker.items()),"marker custody")

    release=rows["r7release"]["outcomes"]
    require({key:(row["activeRetained"],row["receiptPresent"],row["releaseCalls"]) for key,row in release.items()}==
            {"normal":(False,True,1),"removed":(True,False,1),"shadowed":(True,False,0)},"R7 release scope")
    pipe=rows["pipe"]
    require(set(pipe["results"])=={"stdin_callback","stdin_event","stdout_event","stderr_event","confirmation_event"}
            and all(row["firstErrorPreserved"] and row["failedRequestRetained"] and row["secondCommandRejected"]
                    and row["wireWrites"]==(2 if key=="confirmation_event" else 1)
                    for key,row in pipe["results"].items()) and pipe["processesStarted"]==0,"R8 pipe cases")
    reader=rows["reader"]["cases"]
    require(reader=={"released":"VERIFIED_RELEASE","marker_removed":"PRESERVE_UNCERTAIN",
                     "marker_without_receipt":"PRESERVE_MARKER_WITHOUT_RECEIPT","commit_absent":"PRESERVE_UNCOMMITTED",
                     "archive_absent":"PRESERVE_ARCHIVE_ABSENT","receipt_but_active":"PRESERVE_ACTIVE",
                     "lock_busy":"PRESERVE_UNCERTAIN","later_reservation":"VERIFIED_RELEASE"},"R8 reader cases")
    bound_reader=rows["stateBinding"]
    extra=["lock_replaced","original_replaced","wrong_registry"]
    require(bound_reader["cases"]==dict(reader,**dict.fromkeys(extra,"PRESERVE_UNCERTAIN"))
            and bound_reader["canonicalRegistryAccesses"]==0 and bound_reader["canonicalRecordsWritten"]==0
            and not bound_reader["pixInsightStarted"],"independent registry and lock proof")
    subject=rows["r8subject"]
    require(subject["schema"]=="BKL046_R4_R18_COMMON_REVIEW_SUBJECT_R8" and
            not subject["deploymentAuthorized"] and not subject["signedReviewsProduced"],"R8 disposition")
    for name in ("r6","marker","r7release","reader"):
        require(rows[name]["canonicalRegistryAccesses"]==0 and not rows[name]["pixInsightStarted"],name)
    return dict(r6WitnessLaunches=2, r7PostExitRelease=release, archiveMarkerCases=len(marker),
                r8PipeCases=len(pipe["results"]), r8ReadonlyRecovery=reader,
                registryBoundRecoveryReplica=bound_reader["cases"],
                r8DraftSha256=digest(raw["r8subject"]), completeLauncherReviewedAndApproved=False)


def mars_state(mars):
    require(mars["files"]==165 and mars["probePins"]==57 and len(mars["changed"])==14 and
            mars["sameInputsByteIdentical"] and mars["unsignedProductionRejected"] and
            set(mars["entrypoints"])=={"launcher","probe"} and
            all(row["argvVerified"] and row["changedCurrentRejected"] and not row["started"]
                for row in mars["entrypoints"].values()) and
            not (mars["canonicalRegistryAccessed"] or mars["nativeAdmissionRequested"] or mars["PixInsightStarted"]),
            "MARS R6 replica")
    return dict(controllerFilesVerified=165, probePinsVerified=57, isolatedEntries=list(sorted(mars["entrypoints"])),
                scienceExecuted=False, operationalQualification=False)


def main(root,output):
    pins,raw,rows=sources(root)
    previous=rows["ledger"]
    coverage=dict(criteria=14521,ownerCriteriaOpen=19,requirements=4920,
                  scientificAxesOpen=25,scientificClosures=0,scientificFamiliesOpen=7)
    require(rows["knowledge"]["schema"]=="BKL046_KNOWLEDGE_INCREMENT_V342" and
            previous["schema"]=="BKL046_RESIDUAL_LEDGER_V342" and
            previous["knowledgeSha256"]==digest(raw["knowledge"]) and previous["coverage"]==coverage and
            len(previous["axes"])==25 and all(row["open"] for row in previous["axes"]) and
            len(previous["ownerCriteria"])==19 and not previous["completeGithubTransferVerified"] and
            not previous["finalKnowledgeAccepted"],"historical lineage")
    observation_raw=(root/"osservazione.json").read_bytes()
    observation=json.loads(observation_raw)
    require(observation["host"]=="DSG-SHARED" and observation["pixInsightProcesses"]==0 and
            not observation["adminToken"] and observation["marsService"]=={"status":"Stopped","startType":"Disabled"},
            "VM observation")
    evidence=dict(commonR4=custody(rows,raw),marsZtf=mars_state(rows["mars"]),productionObservation=observation,
                  openBoundaries=[
                   "ARB verified the pipe correction and blocked R8 for reader identity and linkage.",
                   "The registry binding correction passed in replica and requires a pinned operational entrypoint.",
                   "The complete launcher and operational trust are not approved.",
                   "Startup tracing, isolated native behavior and the graphic lifecycle require VM evidence.",
                   "BKL-046 MARS/ZTF science has yet to receive admission and was not executed in this increment.",
                   "The seven families, final knowledge acceptance and complete GitHub transfer are still open."
                  ])
    knowledge=dict(rows["knowledge"],schema="BKL046_KNOWLEDGE_INCREMENT_V343",baseVersion=342,
                   parentSha256=digest(raw["knowledge"]),scientificClosures=0,finalKnowledgeAccepted=False,
                   incrementV343=evidence,sourcePinsV343=pins,observationSha256V343=digest(observation_raw))
    knowledge_raw=encode(knowledge)
    ledger=dict(previous,schema="BKL046_RESIDUAL_LEDGER_V343",knowledgeSha256=digest(knowledge_raw),
                previousLedgerSha256=digest(raw["ledger"]),reconciliationV343=dict(
                    allScientificAxesPreserved=True,allOwnerCriteriaPreserved=True,evidence=evidence,sourcePins=pins))
    for key in previous.keys()-{"schema","knowledgeSha256","previousLedgerSha256"}:
        require(previous[key]==ledger[key],key)
    output.mkdir()
    with (output/"conoscenza-v343.json").open("xb") as file:
        file.write(knowledge_raw)
    with (output/"rendiconto-v343.json").open("xb") as file:
        file.write(encode(ledger))


if __name__=="__main__":
    main(*(Path(value) for value in sys.argv[1:]))

