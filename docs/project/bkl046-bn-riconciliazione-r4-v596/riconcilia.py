"""Reconcile archived R4 and Win32 evidence for a BackgroundNeutralization run."""
import argparse
from datetime import datetime,timezone
from hashlib import sha256
import json
from pathlib import Path
import re
from uuid import UUID

COORDINATOR_SHA = "d09aab4e9e1d20841503dbd6f4a520b7a2d4b738eeb06adecd339f7cf59b2335"
CURRENT_SHA = "da446f4272522fd192f6de3dab61fb63b22a0f4f8491772ae4475ca0cb2518dd"
BINDER_SHA = "aba06ad6ae7b458f044f038a51909d0fc420907166d228a23d98f49a68d4c769"
EXE_SHA = "76d2339130b58be3d112b66cafc578d9f859d80c96842b2ba2dfbbdcdc8b2943"
PROTOCOL = "DSG_PI_SERIAL_V1"
EXPECTED = {"acquired.json","original.json","win32.json","bound-artifacts.json"}
EPOCH = datetime(1601,1,1,tzinfo=timezone.utc)


def need(test,error):
    if not test:
        raise ValueError(error)


def json_read(raw):
    def pairs(items):
        result = dict(items)
        need(len(result)==len(items),"JSON duplicate member")
        return result

    def constant(_):
        raise ValueError("Invalid JSON numeric constant")
    return json.loads(raw,object_pairs_hook=pairs,parse_constant=constant)


def encode(obj):
    return (json.dumps(obj,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()


def digest(raw):
    return sha256(raw).hexdigest()


def stamp(value):
    d = datetime.fromisoformat(value)
    need(d.tzinfo is not None and d.utcoffset().total_seconds()==0,"Clock is not UTC")
    delta = d-EPOCH
    return (delta.days*86400+delta.seconds)*10_000_000+delta.microseconds*10


def process(row):
    need(type(row.get("pid")) is int and row["pid"]>0
         and isinstance(row.get("creationFiletime"),str)
         and re.fullmatch(r"[1-9][0-9]{0,18}",row["creationFiletime"]) is not None,"Invalid process identity")
    return {k:row[k] for k in ("pid","creationFiletime")}


def exit_filetime(row):
    value = row.get("exitFiletime")
    need(isinstance(value,str) and re.fullmatch(r"[1-9][0-9]{0,18}",value) is not None
         and type(row.get("exitCode")) is int,"Exit evidence absent or malformed")
    return int(value)


def reconcile(authority,raws):
    need(authority["schema"]=="BKL046-BN-evidence-pins-v1" and authority["kind"] in ("fixture","observed-candidate")
         and authority["coordinatorSha256"]==COORDINATOR_SHA and authority["currentSha256"]==CURRENT_SHA
         and authority["binderSha256"]==BINDER_SHA,"Coordinator or binder provenance differs")
    files = set(raws)
    need(files in (EXPECTED,EXPECTED|{"released.json"}) and files==set(authority["files"]),"Evidence inventory differs")
    for name,value in raws.items():
        need(digest(value)==authority["files"][name],f"Evidence digest differs: {name}")
    acquired,original,win,bound = (json_read(raws[n]) for n in
                                  ("acquired.json","original.json","win32.json","bound-artifacts.json"))
    op,reservation = authority["operation"],authority["reservation"]
    need(re.fullmatch(r"[a-f0-9]{32}",op) and str(UUID(reservation))==reservation,"Invalid operation or reservation")
    need(set(acquired)=={"protocol","milestone","operation","reservation","coordinatorPid","startedUTC"}
         and acquired["protocol"]==PROTOCOL and acquired["milestone"]=="BKL-046"
         and (acquired["operation"],acquired["reservation"])==(op,reservation)
         and type(acquired["coordinatorPid"]) is int and acquired["coordinatorPid"]>0,"R4 acquired identity differs")
    need(set(original)=={"pid","creationFiletime","callerPid"} and type(original["creationFiletime"]) is int
         and type(original["callerPid"]) is int and original["callerPid"]>0,"R4 original record differs")

    need(win["schema"]=="BKL046-BN-win32-readback-v1" and win["kind"]==authority["kind"]
         and (win["operation"],win["reservation"])==(op,reservation),"Win32 scope differs")
    parent,app = win["originalParent"],win["pixinsight"]
    p,child = process(parent),process(app)
    need(p=={"pid":original["pid"],"creationFiletime":str(original["creationFiletime"])}
         and parent["callerPid"]==original["callerPid"],"Parent differs from R4 ORIGINAL")
    need(app["parentPid"]==p["pid"] and p["pid"]!=child["pid"]
         and app["exeSha256"]==EXE_SHA and app["build"]==1719
         and len({p["pid"],child["pid"],acquired["coordinatorPid"]})==3,"PixInsight child identity differs")
    started = stamp(acquired["startedUTC"])
    p_start,app_start = int(p["creationFiletime"]),int(child["creationFiletime"])
    app_end,p_end = exit_filetime(app),exit_filetime(parent)
    need(started<=p_start<=app_start<app_end<=p_end,"Creation and exit times are out of sequence")

    need(bound["schema"]=="BKL046-BN-bound-artifacts-v1" and bound["kind"]==authority["kind"]
         and (bound["operation"],bound["reservation"])==(op,reservation)
         and bound["originalParent"]==p and bound["pixinsight"]==child
         and bound["bindingSha256"]==authority["bindingSha256"],"Bound artifacts refer to another run")
    count = bound["completedCaseRecords"]
    need(type(count) is int and 0<=count<=24 and bound["completedMatrix"] is (count==24)
         and len(bound["caseSha256"])==count,"Artifact completion differs")
    if "released.json" in raws:
        release = json_read(raws["released.json"])
        need(set(release)==set(acquired)|{"parentExitCode","releasedUTC"}
             and all(release[k]==v for k,v in acquired.items())
             and type(release["parentExitCode"]) is int and release["parentExitCode"]==0
             and parent["exitCode"]==0 and app["exitCode"]==0
             and p_end<=stamp(release["releasedUTC"]) and count==24,"Release contradicts exit or completion")
        status = "RELEASE_CHAIN_CONSISTENT"
    else:
        status = "RELEASE_RECORD_ABSENT"
    return {"schema":"BKL046-BN-R4-evidence-check-v1","kind":authority["kind"],
            "operation":op,"reservation":reservation,"status":status,"completedCaseRecords":count,
            "originalParent":p,"pixinsight":child,"externalCustodyAndAdmissionAuthenticationRequired":True,
            "coordinatorActedByVerifier":False,"scientificClosures":0}


def read_small(path,limit):
    with path.open("rb") as stream:
        raw = stream.read(limit+1)
    need(0<len(raw)<=limit,"Unexpected evidence size")
    return raw


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence",type=Path,required=True)
    parser.add_argument("--authority-sha256",required=True)
    args = parser.parse_args()
    data = read_small(args.evidence/"expected.json",16<<10)
    need(digest(data)==args.authority_sha256,"Expected evidence pin differs")
    auth = json_read(data)
    names = set(auth["files"])
    need(names in (EXPECTED,EXPECTED|{"released.json"}),"Unexpected evidence filename")
    raws = {name:read_small(args.evidence/name,256<<10) for name in names}
    print(encode(reconcile(auth,raws)).decode(),end="")


if __name__ == "__main__":
    main()
