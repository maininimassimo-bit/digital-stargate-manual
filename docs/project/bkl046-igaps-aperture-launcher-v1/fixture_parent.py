"""Exercise the production signed channel with an isolated emulated window and lease."""
from contextlib import nullcontext
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
from parent_channel import action_reader, serve
from archive_readback import PermanentReadback, root_id, valid_ids
from aperture_postexit import read
from terminal_contract import SEAL_LIMIT, SEAL_NAME, marker, verify_seal

node, helper, trust_file, dispatch, results, physical, hosted = map(Path,sys.argv[1:])
window = dict(pid=5530,creationFiletime="134400000010000002",sessionId=1,windowId="0x123")


def pin(raw):
    return sha256(raw).hexdigest()


def checked(path,digest,limit):
    raw=read(path,limit)
    if pin(raw)!=digest:
        raise ValueError("fixture archive pin")
    return raw


roles = {role:dict(path=str(p),identity=root_id(p))
         for role,p in (("H_PHYSICAL",physical),("K_HOSTED_VM",hosted))}
archive = PermanentReadback(roles,checked,json.loads)
decode = action_reader(node,helper,pin(node.read_bytes()),pin(helper.read_bytes()),
                       trust_file,pin(trust_file.read_bytes()))


class Lease:
    def __init__(self,binding):
        self.binding=binding

    def check(self):
        return self.binding


class FixtureParent:
    def __init__(self,folder,binding,lease,allow):
        self.binding=binding
        self.state="NEW"
        self.allow=allow

    def start(self,intent):
        self.state="STARTED"
        return {k:window[k] for k in ("pid","creationFiletime")}

    def select(self):
        self.state="SELECTED"
        return window

    def terminal(self,context,read_seal):
        verify_seal(read_seal(),context)
        assert context["process"]==window
        assert context["originalParent"]==self.binding["originalParent"]
        frame=b"emulated same window"
        note=marker(context).encode("ascii")
        observation={**window,"requestId":context["requestId"],"reservation":context["reservation"],
                     "captureSha256":pin(frame),"consoleSha256":pin(note)}
        assert self.allow("CLOSE",observation)
        instant=datetime.now(timezone.utc).isoformat(timespec="milliseconds")
        end=dict(observation,closedUtc=instant,exitedUtc=instant,sameHandle=True,normalClose=True,
                 code=0,sealSha256=context["sealSha256"])
        self.state="NATIVE_EXITED"
        return dict(frame=frame,console=note,observation=observation,exit=end)


print(os.getpid(),flush=True)
serve(sys.stdin.buffer.readline,lambda item:print(json.dumps(item),flush=True),decode,
      lambda binding:nullcontext(Lease(binding)),FixtureParent,dispatch,
      read_seal=lambda bind: read(results/bind["requestId"]/SEAL_NAME,SEAL_LIMIT),
      verify_archive=archive,validate_ids=valid_ids)
