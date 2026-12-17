"""Exercise the production signed channel with an isolated emulated window and lease."""
from types import ModuleType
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
import collect_guardian_binding as collector
from lease_witness import LeaseWitness
from owned_window import creation, get_current_process

node, helper, trust_file, dispatch, results, physical, hosted, coordinator, state = map(Path,sys.argv[1:])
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


raw = coordinator.read_bytes()
if pin(raw) != "d09aab4e9e1d20841503dbd6f4a520b7a2d4b738eeb06adecd339f7cf59b2335" or state.name != "state-replica":
    raise ValueError("REPLICA_WITNESS_PROFILE")
r4 = ModuleType("pinned_replica_witness")
exec(compile(raw,str(coordinator),"exec"),r4.__dict__)
birth = str(creation(get_current_process()))


def lease_session(binding):
    assert binding["originalParent"] == {"pid":os.getpid(),"creationFiletime":birth}
    return LeaseWitness(state,{**binding,"pid":os.getpid(),"creationFiletime":birth},
                        collector,collector.ProcessObservers(r4.toolhelp))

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


print(json.dumps(dict(pid=os.getpid(),creationFiletime=birth)),flush=True)
serve(sys.stdin.buffer.readline,lambda item:print(json.dumps(item),flush=True),decode,
      lease_session,FixtureParent,dispatch,
      read_seal=lambda bind: read(results/bind["requestId"]/SEAL_NAME,SEAL_LIMIT),
      verify_archive=archive,validate_ids=valid_ids)
