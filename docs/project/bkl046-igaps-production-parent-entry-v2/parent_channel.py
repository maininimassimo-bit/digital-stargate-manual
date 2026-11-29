"""One authenticated process-owned GUI session, with the coordinator lease held by the caller."""
from base64 import b64decode
from hashlib import sha256
import json
import os
import re
from pathlib import Path
import subprocess

LIMIT=65536
OPERATION="BKL046_IGAPS_NATIVE_BILINEAR_DSG_SHARED_001"


def need(value,code):
    if not value:
        raise ValueError(code)


def stable_file(path,expected):
    with Path(path).open("rb") as stream:
        from hashlib import file_digest
        need(file_digest(stream,"sha256").hexdigest()==expected,"IGAPS_PARENT_COMPONENT_PIN")


def action_reader(node,helper,node_pin,helper_pin,trust,trust_pin):
    def decode(packet):
        stable_file(node,node_pin)
        stable_file(helper,helper_pin)
        checked=subprocess.run([str(node),str(helper),str(trust),trust_pin],
            input=packet,stdout=subprocess.PIPE,stderr=subprocess.PIPE,check=False,
            timeout=10,creationflags=subprocess.CREATE_NO_WINDOW)
        need(checked.returncode==0 and 0<len(checked.stdout)<=32768,"IGAPS_PARENT_UNAUTHENTICATED_ACTION")
        return json.loads(checked.stdout)
    return decode


def serve(readline,write,decode,lease_session,make_parent,root,*,read_seal,verify_archive,validate_ids):
    seq=1
    binding=None
    current_action=None
    parent=None
    def authorize(operation,payload):
        need(current_action==operation,"IGAPS_PARENT_ACTION_NOT_AUTHORIZED")
        return all(payload.get(k)==binding[k] for k in ("requestId","reservation"))

    def read_lease():
        held=lease.check()
        return dict(held,originalParent=binding["originalParent"])

    def next_action():
        supplied=readline(LIMIT+1)
        need(bool(supplied) and supplied.endswith(b"\n") and len(supplied)<=LIMIT,
             "IGAPS_PARENT_ACTION_FRAME")
        return decode(supplied)

    first=next_action()
    need(type(first["seq"]) is int and first["seq"]==1 and first["action"]=="OPEN",
         "IGAPS_PARENT_ACTION_ORDER")
    binding=first["data"]
    need(validate_ids(binding),"IGAPS_PARENT_INVALID_IDS")
    need(binding["operation"]==OPERATION and binding["subjectSha256"]==first["subjectSha256"] and
         all(binding[k]==first[k] for k in ("requestId","reservation")) and
         type(binding["originalParent"]["pid"]) is int and binding["originalParent"]["pid"]==os.getpid(),
         "IGAPS_PARENT_OPEN_BINDING")
    with lease_session(binding) as lease:
        read_lease()
        run=Path(root)/binding["requestId"]
        parent=make_parent(run,binding,read_lease,authorize)
        state="OPEN"
        write({"seq":seq,"status":state})
        while state!="FINISHED":
            packet=next_action()
            seq+=1
            need(type(packet["seq"]) is int and packet["seq"]==seq and
                 packet["subjectSha256"]==binding["subjectSha256"] and
                 packet["requestId"]==binding["requestId"] and packet["reservation"]==binding["reservation"],
                 "IGAPS_PARENT_ACTION_SCOPE")
            action=packet["action"]
            allowed={"OPEN":"START","STARTED":"SELECT","SELECTED":"DISPATCH",
                     "DISPATCHED":"TERMINAL","NATIVE_EXITED":"FINISH"}
            need(action==allowed[state],"IGAPS_PARENT_ACTION_ORDER")
            read_lease()
            data=packet["data"]
            answer={}
            current_action={"START":"START","DISPATCH":"DISPATCH","TERMINAL":"CLOSE"}.get(action)
            if action=="START":
                answer=parent.start()
                state="STARTED"
            elif action=="SELECT":
                answer=parent.select(data["title"])
                state="SELECTED"
            elif action=="DISPATCH":
                raw=b64decode(data["intentBase64"],validate=True)
                answer=parent.dispatch(raw,data["intentSha256"],data["selector"])
                state="DISPATCHED"
            elif action=="TERMINAL":
                captured=parent.terminal(data["context"],lambda:read_seal(binding))
                for role,name in (("frame","frame.bmp"),("console","console.txt")):
                    with (run/name).open("xb") as stream:
                        stream.write(captured[role])
                        stream.flush()
                        os.fsync(stream.fileno())
                answer={"exit":captured["exit"],"observation":captured["observation"]}
                state="NATIVE_EXITED"
            else:
                need(parent.state=="NATIVE_EXITED","IGAPS_PARENT_EXIT_NOT_OBSERVED")
                need(data.get("readbackVerified") is True and
                                          data.get("requestId")==binding["requestId"] and data.get("reservation")==binding["reservation"] and
                     all(type(data.get(k)) is str and re.fullmatch("[a-f0-9]{64}",data[k]) for k in
                         ("archiveSha256","receiptSha256")),
                     "IGAPS_PARENT_FINISH_ARCHIVE")
                answer=verify_archive(binding,data)
                read_lease()
                state="FINISHED"
            current_action=None
            write({"seq":seq,"status":state,"value":answer})
