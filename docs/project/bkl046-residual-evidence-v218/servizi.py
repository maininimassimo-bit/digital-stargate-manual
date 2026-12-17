"""Collect the live FD3 binding and verify exit artifacts for the R4 operator."""
from hashlib import sha256
import json
import re

OPERATION="BKL046_DRIZZLE_LAYOUT_DSG_SHARED_001"
LAYOUT=bytes.fromhex("0000803f000000800000003e")
HEX=re.compile(r"[a-f0-9]{64}")


def need(ok,reason):
    if not ok:
        raise ValueError(reason)


def digest(raw):
    return sha256(raw).hexdigest()


def collect_binding(ack, guardian, policy, *, state, watcher, read_records, observe_bound):
    need(ack["status"]=="ORIGINAL_BOUND" and ack["pid"]!=guardian,"not the original R4 acknowledgement")
    with watcher.open(guardian) as handle:
        row=watcher.sample({guardian:handle})[guardian]
        records=read_records(state,guardian)
        value=json.loads(records[0][0])
        frame=dict(operation=OPERATION,reservation=value["reservation"],operatorPid=ack["callerPid"],
                   guardianPid=guardian,guardianCreationFiletime=str(row["creationFiletime"]),
                   parentPid=ack["pid"],parentCreationFiletime=ack["creationFiletime"],
                   subjectSha256=policy["subjectSha256"],descriptorSha256=policy["descriptorSha256"])
        need(all(HEX.fullmatch(frame[key]) for key in ("subjectSha256","descriptorSha256")),
             "operator subject or descriptor pin invalid")
        with observe_bound(state,frame,watcher,read_records) as current:
            result=current()
            need(result["reservation"]==frame["reservation"]
                 and records==read_records(state,guardian)
                 and watcher.sample({guardian:handle})[guardian]==row,"operator binding changed")
        return frame


def verify_exit(directory,frame,read_stable):
    limits={"parent-exit.json":2048,"normal-exit.json":8192,"terminal.json":4096,"capture.bmp":268435510,
            "owned-console.log":65536,"output/layout.f32le":12}
    evidence={leaf:read_stable(directory/leaf,limit=limit) for leaf,limit in limits.items()}
    parent,normal,terminal=(json.loads(evidence[leaf][0]) for leaf in
                            ("parent-exit.json","normal-exit.json","terminal.json"))
    keys=("operation","reservation","parentPid","parentCreationFiletime","subjectSha256","descriptorSha256")
    need(parent==dict({key:frame[key] for key in keys},schema="BKL046_DRIZZLE_PARENT_EXIT_V1",
                      normalExitSha256=digest(evidence["normal-exit.json"][0])),"parent exit evidence differs")
    need(normal["schema"]=="BKL046_LAYOUT_ORIGINAL_NORMAL_EXIT_V1"
         and normal["reservation"]==frame["reservation"] and type(normal["childExitCode"]) is int
         and normal["childExitCode"]==0 and normal["scientificClosures"]==0
         and normal["terminalSha256"]==digest(evidence["terminal.json"][0])
         and normal["captureSha256"]==digest(evidence["capture.bmp"][0])
         and normal["consoleSha256"]==digest(evidence["owned-console.log"][0]),
         "normal exit or artifact pin differs")
    need(evidence["capture.bmp"][0].startswith(b"BM") and evidence["output/layout.f32le"][0]==LAYOUT
         and terminal["schema"]=="BKL046_PIPE_LAYOUT_NATIVE_SMOKE_RECEIPT_V2"
         and terminal["reservation"]==frame["reservation"]
         and terminal["descriptorSha256"]==frame["descriptorSha256"]
         and terminal["childPid"]==normal["window"]["pid"]
         and terminal["childCreationFiletime"]==normal["window"]["creationFiletime"]
         and terminal["layout"]=={"bytes":12,"sha256":digest(LAYOUT)}
         and terminal["drizzleIntegrationCalls"]==0 and terminal["helperExitCode"]==0,
         "native layout exit context differs")
    need(all(read_stable(directory/leaf,limit=limits[leaf])==record for leaf,record in evidence.items()),
         "exit evidence changed")
    return True
