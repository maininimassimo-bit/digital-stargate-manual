"""Bind a normal-close action to the original process exit and observed window."""
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import sys

EPOCH = datetime(1601,1,1,tzinfo=timezone.utc)

def time_filetime(stamp):
    text = stamp.replace("Z","+00:00")
    timestamp = datetime.fromisoformat(text)
    if timestamp.tzinfo is None or timestamp.utcoffset().total_seconds() != 0:
        raise ValueError("UTC_CLOCK_REQUIRED")
    delta = timestamp - EPOCH
    return (delta.days*86400+delta.seconds)*10_000_000+delta.microseconds*10

def verify(begin, identity, action, ended, frame, tree, window_absent):
    same = {key:begin[key] for key in ("pid","creationFiletime")}
    if not all({key:row[key] for key in same}==same for row in (identity,action,ended)):
        raise ValueError("CLOSE_PROCESS_IDENTITY_MISMATCH")
    if (identity["parentPid"]!=begin["parentPid"] or identity["hwnd"]!=action["hwnd"]
        or identity["session"]<=0 or action["action"]!="sky.click" or not window_absent):
        raise ValueError("CLOSE_WINDOW_SCOPE_MISMATCH")
    if (sha256(frame).hexdigest()!=action["frameSha256"] or sha256(tree).hexdigest()!=action["treeSha256"]):
        raise ValueError("PRECLOSE_EVIDENCE_CHANGED")
    birth, exit_time = int(same["creationFiletime"]),int(ended["exitFiletime"])
    before, sent = (time_filetime(value) for value in (identity["observedUTC"],action["sentUTC"]))
    if not (birth<=before<=sent<=exit_time and sent-before<=30*10_000_000
            and exit_time-sent<=15*10_000_000):
        raise ValueError("CLOSE_TIME_OR_EXIT_UNCONFIRMED")
    if ended["exitCode"]!=0:
        raise ValueError("CLOSE_NONZERO_EXIT")
    return {"pid":same["pid"],"creationFiletime":same["creationFiletime"],"hwnd":identity["hwnd"],
            "session":identity["session"],"closeToExitMs":round((exit_time-sent)/10000,1),
            "lifetimeMs":round((exit_time-birth)/10000,1),"exitCode":0,
            "frameSha256":action["frameSha256"],"treeSha256":action["treeSha256"]}

def main(folder):
    root=Path(folder)
    begin,identity,action,ended,surface=(json.loads((root/name).read_bytes())
        for name in ("avvio.json","identita.json","azione.json","uscita.json","dopo.json"))
    frame=(root/"preclose-frame.jpg").read_bytes()
    tree=(root/"preclose-tree.txt").read_bytes()
    args=(begin,identity,action,ended,frame,tree,surface["windowAbsent"])
    result=verify(*args)
    assert result["lifetimeMs"]<75000
    rejected=[]
    for index,name,value,label in (
        (2,"pid",begin["pid"]+1,"CLOSE_PROCESS_IDENTITY_MISMATCH"),
        (2,"hwnd",str(int(identity["hwnd"])+1),"CLOSE_WINDOW_SCOPE_MISMATCH"),
        (2,"sentUTC","1601-01-01T00:00:00Z","CLOSE_TIME_OR_EXIT_UNCONFIRMED"),
        (3,"exitCode",1,"CLOSE_NONZERO_EXIT"),
        (2,"frameSha256","0"*64,"PRECLOSE_EVIDENCE_CHANGED"),
    ):
        changed=list(args)
        changed[index]={**args[index],name:value}
        try:
            verify(*changed)
        except ValueError as error:
            assert str(error)==label
            rejected.append(name)
        else:
            raise AssertionError(name)
    print(json.dumps({"schema":"BKL046-BN-live-witness-close-v619",**result,
                      "timerMs":75000,"negativeChecks":rejected,"pixInsightStarted":False,
                      "nativeAdmissionRequested":False},indent=2))

if __name__=="__main__":
    main(sys.argv[1])
