from hashlib import sha1,sha256
import json
from pathlib import Path
import sys


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def digest(raw):
    return sha256(raw).hexdigest()


def inspect(root):
    subject_raw=(root/"soggetto.json").read_bytes()
    subject=json.loads(subject_raw)
    pins_raw=(root/"fonti.json").read_bytes()
    pins=json.loads(pins_raw)
    need(digest((root/"DECISIONE.md").read_bytes())==subject["decisionSha256"] and
         digest(pins_raw)==subject["sourcePinsSha256"] and
         len(pins)==subject["sourceCount"]==12 and not subject["productionAuthorized"],"Exact review subject")
    sources={}
    for pin in pins:
        name=pin["name"]
        need(name not in sources and pin["file"]==name+".json","Unique scoped source")
        raw=(root/"fonti"/pin["file"]).read_bytes()
        header=f"blob {len(raw)}\0".encode()
        need((len(raw),digest(raw),sha1(header+raw).hexdigest())==
             (pin["bytes"],pin["sha256"],pin["gitBlob"]),name)
        sources[name]=json.loads(raw)
    need(sources["arb"]["status"]=="BLOCKED" and not sources["arb"]["signed"] and
         sources["arb"]["subjectSha256"]==subject["previousArbSubject"],"Earlier review remains blocked")
    need(sources["permit"]["cases"]["same_bytes_replacement"]=="REFUSED" and
         sources["permit"]["cases"]["primary_error"]=="CUSTODY_PRIMARY_CLOSE_RECORDED","Permit correction")
    need(not sources["launch"]["cases"]["carrier_lost_before_call"]["childCreated"] and
         sources["launch"]["cases"]["carrier_lost_with_child"]["effectObserved"],"Creation boundary")
    need(sources["job"]["cases"]["before_effect"]["repeats"]==8 and
         not sources["job"]["cases"]["before_effect"]["effect"],"Job witness")
    for mode in ("custody_lost","revoked_after_resume"):
        row=sources["exit"]["cases"][mode]
        need(row["observedExitCode"]==0 and not row["zeroExitAccepted"],mode)
    for mode in ("lost_before_surrender","lost_before_resume","lost_before_effect"):
        row=sources["guardian"]["cases"][mode]
        need(not row["effectObserved"] and not row["normalExitEligible"],mode)
    parent=sources["parent"]["cases"]
    need(parent["delay_close"]["effectObserved"] and parent["delay_close"]["parentExitObservedByOriginalHandle"]
         and parent["delay_close"]["releaseReceiptAbsent"] and not parent["lost_running"]["effectObserved"],
         "Reactive cancellation counterexample")
    channel=sources["channel"]["cases"]
    need(channel["live"]["effectObserved"] and
         not channel["guardian-lost"]["resumed"] and
         all(not channel[k]["handoffAccepted"] for k in ("alias","foreign-scope","missing-ack")),
         "Pipe admission")
    archive=sources["archive"]["cases"]
    need(archive["before-rename"]=="STAGE_ONLY" and archive["after-rename"]=="FINAL_COMPLETE" and
         sources["archive"]["formalReleaseNotPerformed"],"Archive visibility versus confirmation")
    need(sources["release"]["cases"]["response_lost"]["receiptPresent"] and
         not sources["release"]["cases"]["response_lost"]["acknowledgement"] and
         sources["nodeRelease"]["cases"]["response-lost"]["releaseWrites"]==1,
         "Lost release response")
    need(not sources["reviews"]["productionPolicyInstalled"] and
         sources["reviews"]["ephemeralCommonAndScientificReviews"],"Review fixture scope")
    for row in sources.values():
        need(not row.get("nativeAdmissionRequested",row.get("admissionRequested",False)) and
             not row["pixInsightStarted"],"Replica only")
    return dict(subjectSha256=digest(subject_raw),verifiedSources=len(sources),earlierArbBlocked=True,
                delayedCancellationEffectVerified=True,productionAuthorized=False)


if __name__=="__main__":
    print(json.dumps(inspect(Path(sys.argv[1])),sort_keys=True))
