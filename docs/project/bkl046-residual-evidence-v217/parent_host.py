"""One EOF-framed continuation for the exact original layout parent."""
from hashlib import sha256
import json
import msvcrt
import os
import re

OPERATION="BKL046_DRIZZLE_LAYOUT_DSG_SHARED_001"
HEX=re.compile(r"[a-f0-9]{64}")
UUID=re.compile(r"[a-f0-9]{8}-[a-f0-9]{4}-4[a-f0-9]{3}-[89ab][a-f0-9]{3}-[a-f0-9]{12}")


def need(ok,reason):
    if not ok:
        raise ValueError(reason)


def unique(pairs):
    obj={}
    for key,value in pairs:
        need(key not in obj,"duplicate continuation field")
        obj[key]=value
    return obj


def receive_fd3(self_identity, read_one_frame, policy):
    me=self_identity()
    identity=f"{me['pid']} {me['creationFiletime']}\n".encode("ascii")
    msvcrt.setmode(3,os.O_BINARY)
    with os.fdopen(3,"wb",buffering=0) as channel:
        need(channel.write(identity)==len(identity),"original FD3 identity write incomplete")
    frame=json.loads(read_one_frame(0),object_pairs_hook=unique)
    need(set(frame)=={"operation","reservation","operatorPid","guardianPid","guardianCreationFiletime",
                     "parentPid","parentCreationFiletime","subjectSha256","descriptorSha256"},
         "original continuation fields differ")
    need(frame["operation"]==OPERATION and frame["parentPid"]==me["pid"]
         and frame["operatorPid"]==os.getppid() and frame["parentCreationFiletime"]==me["creationFiletime"],
         "continuation does not identify the original parent")
    need(type(frame["guardianPid"]) is int and frame["guardianPid"]>0
         and frame["guardianPid"] not in (me["pid"],os.getppid())
         and re.fullmatch(r"[1-9][0-9]{14,19}",frame["guardianCreationFiletime"]) is not None,
         "invalid continuation guardian identity")
    need(UUID.fullmatch(frame["reservation"]) is not None and
         all(HEX.fullmatch(frame[key]) and frame[key]==policy[key]
             for key in ("subjectSha256","descriptorSha256")), "continuation reservation or subject differs")
    return frame


def run(directory, policy, *, modules, node, verifier, observe_console):
    envelope=receive_fd3(modules["native_identity"].self_identity,modules["parent_barrier"].read_one_frame,policy)
    outcome=modules["parent"].run_original_parent(
        directory,envelope,policy,modules=modules,node=node,verifier=verifier,observe_console=observe_console)
    raw,_=modules["collector"].read_stable(directory/"normal-exit.json",limit=8192)
    record=json.loads(raw)
    need(record==outcome and record["schema"]=="BKL046_LAYOUT_ORIGINAL_NORMAL_EXIT_V1"
         and record["reservation"]==envelope["reservation"] and record["childExitCode"]==0,
         "supervisor did not attest normal native exit")
    released_candidate={key:envelope[key] for key in
                        ("operation","reservation","parentPid","parentCreationFiletime","subjectSha256","descriptorSha256")}
    released_candidate.update(schema="BKL046_DRIZZLE_PARENT_EXIT_V1",normalExitSha256=sha256(raw).hexdigest())
    with (directory/"parent-exit.json").open("x",encoding="utf-8",newline="\n") as out:
        out.write(json.dumps(released_candidate,sort_keys=True)+"\n")
        out.flush()
        os.fsync(out.fileno())
    return released_candidate
