"""Read process and registry authority for one canonical Drizzle transport."""
from contextlib import ExitStack
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
from types import ModuleType

ROOT=Path(__file__).resolve().parent
CONFIG=json.loads((ROOT/"protocollo.json").read_bytes())


def need(ok,label):
    if not ok:
        raise ValueError(label)


def sha(data):
    return sha256(data).hexdigest()


def pinned(path,pin,name):
    data=path.read_bytes()
    need(sha(data)==pin,"module pin "+name)
    value=ModuleType(name)
    value.__file__=str(path)
    sys.modules[name]=value
    exec(compile(data,str(path),"exec"),value.__dict__)
    return value


def read():
    data=sys.stdin.buffer.readline(4097)
    if not data:
        return None
    need(len(data)<=4096 and data.endswith(b"\n"),"bounded authority frame")
    return json.loads(data)


def reply(**record):
    print(json.dumps(record,separators=(",",":")),flush=True)


def canonical_descriptors(coordinator, state):
    expected_root = Path("K:/DigitalStarGate/pixinsight-coordination-20261114-r1")
    need(coordinator == expected_root/"coordinator.py" and state == expected_root/"state"
         and state.resolve(strict=True) == state, "canonical R4 state required")
    descriptor = expected_root/"CURRENT.json"
    raw = descriptor.read_bytes()
    need(sha(raw) == CONFIG["currentPin"] and
         sha((expected_root/"MANIFEST-R4.json").read_bytes()) == CONFIG["manifestPin"],
         "installed R4 descriptor changed")
    current = json.loads(raw)
    need(Path(current["root"]) == expected_root and Path(current["sharedState"]) == state
         and current["identityProtocol"] == "DSG_PARENT_IDENTITY_FD3_V2",
         "canonical R4 descriptor differs")
    return current


def serve(coordinator,helpers,witness,state):
    canonical_descriptors(coordinator,state)
    c=pinned(coordinator,CONFIG["coordinatorPin"],"verified_r4")
    pinned(helpers/"binding.py",CONFIG["bindingSourcePin"],"binding")
    observer=pinned(helpers/"collect_binding.py",CONFIG["collectorSourcePin"],"collector")
    initial=read()
    need(initial and set(initial)=={"binding","command","seq"} and
         initial["command"]=="OPEN" and initial["seq"]==1,"authority open")
    b=initial["binding"]
    role=("pid","guardianPid","operatorPid","peerPid","helperPid")
    need(all(type(b[k]) is int and b[k]>0 for k in role) and len({b[k] for k in role})==5
         and b["helperPid"]==os.getppid(),"actual calling process")
    lease=b["reservation"]
    need(len(lease)==36 and all(char in "0123456789abcdef-" for char in lease),"reservation")
    identifiers=tuple(b[k] for k in role)
    watcher=observer.ProcessObservers(c.toolhelp)
    with ExitStack() as stack:
        handles={pid:stack.enter_context(watcher.open(pid)) for pid in identifiers}
        active=state/"active.json"
        acquired=state/(lease+"-acquired.json")
        original=state/(lease+"-original.json")

        def current():
            canonical_descriptors(coordinator,state)
            before=watcher.sample(handles)
            rows=[observer.read_stable(p) for p in (active,acquired,original)]
            need(rows==[observer.read_stable(p) for p in (active,acquired,original)]
                 and before==watcher.sample(handles),"authority changed during read")
            lease_raw,copy_raw,identity=(item[0] for item in rows)
            need(lease_raw==copy_raw and sha(lease_raw)==b["activeSha256"]
                 and sha(identity)==b["originalSha256"],"registry bytes changed")
            record=json.loads(lease_raw)
            need(record["reservation"]==lease and record["operation"]=="BKL046_DRIZZLE_LAYOUT_DSG_SHARED_001" and
                 record["milestone"]=="BKL-046" and record["coordinatorPid"]==b["guardianPid"],
                 "different canonical authority")
            child,guard,operator,peer,helper=(before[pid] for pid in identifiers)
            need(child["parentPid"]==guard["parentPid"]==operator["pid"] and
                 str(child["creationFiletime"])==b["creationFiletime"] and
                 guard["creationFiletime"]<child["creationFiletime"],"different process ancestry")
            need(json.loads(identity)==dict(pid=b["pid"],callerPid=b["operatorPid"],
                 creationFiletime=int(b["creationFiletime"])),"different original record")
            need(peer["parentPid"]==child["pid"] and helper["parentPid"]==peer["pid"],
                 "different peer or helper ancestry")
            need(str(peer["creationFiletime"])==b["peerCreationFiletime"] and
                 str(helper["creationFiletime"])==b["helperCreationFiletime"] and
                 child["creationFiletime"]<=peer["creationFiletime"]<=helper["creationFiletime"],
                 "different peer or helper creation time")
            return sha(lease_raw+identity)

        reply(seq=1,ok=True,current=current())
        seq=1
        while (packet:=read()) is not None:
            seq+=1
            if packet!={"seq":seq,"command":"CHECK"}:
                reply(seq=seq,ok=False,code="authority sequence")
                return
            try:
                generation=current()
            except (OSError,ValueError,KeyError) as err:
                reply(seq=seq,ok=False,code=str(err)[:200])
                return
            reply(seq=seq,ok=True,current=generation)


if __name__=="__main__":
    try:
        serve(*map(Path,sys.argv[1:]))
    except (ValueError,OSError,KeyError) as err:
        reply(seq=1,ok=False,code=str(err)[:200])
        raise SystemExit(3)
