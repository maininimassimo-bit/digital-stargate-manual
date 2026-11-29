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

WITNESS_SHA = "36010bd101568ee58820d4d4bfd2cdc5b45006f5a2c46bca366f8c59cd09ae4c"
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
    binding=initial["binding"]
    peer=binding["nativePeer"]
    if (not isinstance(peer,dict) or set(peer)!={"pid","creationFiletime"}
        or type(peer["pid"]) is not int or not 0<peer["pid"]<2**32
        or peer["pid"] in (binding["pid"],binding["operatorPid"],binding["guardianPid"])):
        raise ValueError("LEASE_CHANNEL_NATIVE_FIELDS")
    observers=collector.ProcessObservers(c.toolhelp)
    with witness.LeaseWitness(state,binding,collector,observers) as live, observers.open(peer["pid"]) as native:
        def confirm_native():
            fact=observers.sample({peer["pid"]:native})[peer["pid"]]
            if fact["parentPid"]!=binding["pid"] or str(fact["creationFiletime"])!=peer["creationFiletime"]:
                raise ValueError("LEASE_CHANNEL_NATIVE_ID")
        confirm_native()
        write(dict(seq=seq,ok=True))
        while (packet:=read()) is not None:
            seq+=1
            if packet!={"command":"CHECK","seq":seq} or type(packet["seq"]) is not int:
                write(dict(seq=seq,ok=False,code="LEASE_CHANNEL_SEQUENCE"))
                return
            try:
                confirm_native()
                current=live.check()
                confirm_native()
            except (ValueError,OSError) as error:
                write(dict(seq=seq,ok=False,code=str(error)[:240]))
                return
            write(dict(seq=seq,ok=True,current=current))


if __name__=="__main__":
    try:
        coordinator,helpers,witness,state=(Path(p) for p in sys.argv[1:])
        root=Path("K:/DigitalStarGate/pixinsight-coordination-20261114-r1")
        if coordinator!=root/"coordinator.py" or state!=root/"state":
            raise ValueError("IGAPS_APERTURE_CANONICAL_R4_PATH")
        serve(coordinator,helpers,witness,state)
    except (ValueError,OSError) as error:
        write(dict(seq=1,ok=False,code=str(error)[:240]))
        raise SystemExit(1)
