"""Exercise the receipt guard and the real SCM query without creating a service."""
import copy
import json
from pathlib import Path
import runpy
import sys
from uuid import uuid4

root = Path(__file__).parent
verifier = runpy.run_path(str(root/"verifica-scm.py"))
check,expected,inspect = (verifier[k] for k in ("check","expected","inspect"))
real = verifier["Windows"]()
service,folder = expected(uuid4().hex[:12])
native = real.query(service)
if native!={"openError":1060} or verifier["exists_without_redirect"](folder):
    raise ValueError("Dedicated absent-name probe unexpectedly exists")
tag = "abcdef432109"
name,root_name = expected(tag)
candidate = {
    "service":name,"root":str(root_name),"qualified":True,"deleted":True,"stage":"verified",
    "processExit":0,"recovery":None,"canonicalStillDisabled":True,"pixInsightClosed":True,
    "serviceResult":{"schema":"BKL046_SCM_PIPE_LOOP_RESULT_V1","service":name,"session":0,
        "clientSession":1,"serviceSidVerified":True,"restricted":True,"bothPeerHandlesVerified":True,
        "bothPipeDirectionsVerified":True,"dpapiRoundTrip":True,"actualIssuerPermits":False,
        "pixInsightStarted":False},
    "complete.json":{"issuerAcknowledged":True,"observerAcknowledged":True},
}


def expect_rejection(label,code,alter=None,error=1060,leftover=False,canonical=True,pi=True):
    altered = copy.deepcopy(candidate)
    if alter:
        alter(altered)
    try:
        check(altered,tag,lambda _:{"openError":error},lambda _:leftover,lambda:canonical,lambda:pi)
    except ValueError as exc:
        if str(exc)==code:
            return dict(case=label,reason=code)
        raise
    raise ValueError("Unexpected acceptance")


valid = check(candidate,tag,lambda _:native,lambda _:False,lambda:True,lambda:True)
if not valid["localLabCleanupVerified"] or valid["nativeAdmissionRequested"]:
    raise ValueError("Valid fixture state differs")
cases = [
    expect_rejection("markedForDeletion","LAB_MARKED_FOR_DELETE",error=1072),
    expect_rejection("serviceStillRegistered","LAB_ABSENCE_UNCONFIRMED",error=0),
    expect_rejection("queryDenied","LAB_ABSENCE_UNCONFIRMED",error=5),
    expect_rejection("directoryPresent","LAB_DIRECTORY_REMAINS",leftover=True),
    expect_rejection("foreignRoot","RECEIPT_SCOPE",lambda row:row.update(root="C:/")),
    expect_rejection("controllerFailure","INCOMPLETE_RECEIPT",lambda row:row.update(processExit=1)),
    expect_rejection("cleanupUncertain","INCOMPLETE_RECEIPT",lambda row:row.update(recovery="uncertain")),
    expect_rejection("booleanSession","RECEIPT_SESSION0",lambda row:row["serviceResult"].update(session=False)),
    expect_rejection("nonRestricted","RECEIPT_SESSION0",lambda row:row["serviceResult"].update(restricted=False)),
    expect_rejection("wrongPeer","RECEIPT_SESSION0",lambda row:row["serviceResult"].update(bothPeerHandlesVerified=False)),
    expect_rejection("missingAcknowledgment","RECEIPT_ACK",lambda row:row.pop("complete.json")),
    expect_rejection("canonicalChanged","CANONICAL_STATE_CHANGED",canonical=False),
    expect_rejection("pixInsightOpen","CANONICAL_STATE_CHANGED",pi=False),
]
try:
    json.loads('{"deleted":true,"deleted":false}',object_pairs_hook=verifier["unique_pairs"])
except ValueError as exc:
    if str(exc)!="DUPLICATE_RECEIPT_KEY":
        raise
    cases.append(dict(case="duplicateKey",reason=str(exc)))
else:
    raise ValueError("Duplicate key was accepted")
state = inspect(None)
report = dict(schema="BKL046_ZTF_SCM_READBACK_QUALIFICATION_V1",
              positiveSyntheticReceiptAccepted=True,negativeFixtures=cases,
              absentActualServiceOpenError=native["openError"],liveReadOnly=state,
              productionScmExchangeObserved=False,productionServiceStarted=False,
              nativeExecutions=0,scientificClosures=0)
with Path(sys.argv[1]).open("x",encoding="utf-8",newline="\n") as out:
    json.dump(report,out,sort_keys=True,indent=2,allow_nan=False)
    out.write("\n")