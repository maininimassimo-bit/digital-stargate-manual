"""Line protocol for one retained IGAPS lease session over inherited pipes."""
import json
from pathlib import Path
import sys

from hashlib import sha256
from types import ModuleType

COORD_SHA = "d09aab4e9e1d20841503dbd6f4a520b7a2d4b738eeb06adecd339f7cf59b2335"
COLLECT_SHA = "8773c1643fd6aa56083e068856ff3b7f6f3bb01278e533002658fd955a197315"
BINDING_SHA = "baced3404c75a45fbb0d8a515c170ad78a018150152a990f08a57015233c9a52"

def load(path,name,expected):
    raw = path.read_bytes()
    if sha256(raw).hexdigest()!=expected:
        raise ValueError("LEASE_CHANNEL_SOURCE_PIN:"+name)
    module = ModuleType(name)
    module.__file__=str(path)
    sys.modules[name]=module
    exec(compile(raw,str(path),"exec"),module.__dict__)
    return module

WITNESS_SHA = "dfec3300e6ab124fc779fd2acfbe3b53f16e2b89507c43d4b701369130bf38bc"
LIMIT = 4096


def read():
    line = sys.stdin.buffer.readline(LIMIT+1)
    if not line:
        return None
    if len(line)>LIMIT or not line.endswith(b"\n"):
        raise ValueError("LEASE_CHANNEL_FRAME")
    return json.loads(line)


def write(obj):
    text = (json.dumps(obj,separators=(",",":"))+"\n").encode()
    if len(text)>LIMIT:
        raise ValueError("LEASE_CHANNEL_RESPONSE")
    sys.stdout.buffer.write(text)
    sys.stdout.buffer.flush()


def serve(coordinator,helpers,witness,state):
    c=load(coordinator,"verified_r4",COORD_SHA)
    load(helpers/"guardian_binding.py","guardian_binding",BINDING_SHA)
    collector=load(helpers/"collect_guardian_binding.py","collector",COLLECT_SHA)
    witness=load(witness,"verified_lease_witness",WITNESS_SHA)
    initial=read()
    if not isinstance(initial,dict) or set(initial)!={"seq","command","binding"} or (
        type(initial["seq"]) is not int or initial["seq"]!=1 or initial["command"]!="OPEN"
    ):
        raise ValueError("LEASE_CHANNEL_OPEN")
    seq=1
    with witness.LeaseWitness(state,initial["binding"],collector,collector.ProcessObservers(c.toolhelp)) as live:
        write(dict(seq=seq,ok=True))
        while (packet:=read()) is not None:
            seq+=1
            if packet!={"command":"CHECK","seq":seq} or type(packet["seq"]) is not int:
                write(dict(seq=seq,ok=False,code="LEASE_CHANNEL_SEQUENCE"))
                return
            try:
                current=live.check()
            except (ValueError,OSError) as error:
                write(dict(seq=seq,ok=False,code=str(error)[:240]))
                return
            write(dict(seq=seq,ok=True,current=current))


if __name__=="__main__":
    serve(*(Path(p) for p in sys.argv[1:]))
