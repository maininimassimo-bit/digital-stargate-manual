"""Load exact bytes for the read-only R4 observer chain."""
from builtins import __import__ as runtime_import
import builtins
from hashlib import sha256
from pathlib import Path
import types

ROOT=Path(__file__).parent.parent
R4=Path("K:/DigitalStarGate/pixinsight-coordination-20261114-r1")
stream=ROOT/"BKL046-Stream34-candidata-local-v11"
PINS={
    "binding":(stream/"guardian_binding.py","baced3404c75a45fbb0d8a515c170ad78a018150152a990f08a57015233c9a52"),
    "collector":(stream/"collect_guardian_binding.py","8773c1643fd6aa56083e068856ff3b7f6f3bb01278e533002658fd955a197315"),
    "r4":(R4/"coordinator.py","d09aab4e9e1d20841503dbd6f4a520b7a2d4b738eeb06adecd339f7cf59b2335"),
    "current":(R4/"CURRENT.json","da446f4272522fd192f6de3dab61fb63b22a0f4f8491772ae4475ca0cb2518dd"),
    "manifest":(R4/"MANIFEST-R4.json","61d38f0160ba2650cea167e7e1a5fbe5af1d4b448ddc085f2f8845f36e7a4150"),
}


def read_sources():
    snapshots={}
    for role,(path,pin) in PINS.items():
        raw=path.read_bytes()
        if sha256(raw).hexdigest()!=pin:
            raise ValueError("PJSR_R4_PIN:"+role)
        snapshots[role]=raw
    return snapshots


def load_verified(snapshots):
    if set(snapshots)!=set(PINS):
        raise ValueError("PJSR_R4_SOURCE_SET")
    for role,raw in snapshots.items():
        if type(raw) is not bytes or sha256(raw).hexdigest()!=PINS[role][1]:
            raise ValueError("PJSR_R4_PIN:"+role)

    def evaluate(role,private_import=runtime_import):
        file=str(PINS[role][0])
        module=types.ModuleType("pjsr_checked_"+role)
        module.__file__=file
        module.__dict__["__builtins__"]={**vars(builtins),"__import__":private_import}
        exec(compile(snapshots[role],file,"exec"),module.__dict__)
        return module

    binding=evaluate("binding")
    def collector_import(name,globals=None,locals=None,fromlist=(),level=0):
        if name=="guardian_binding" and level==0:
            return binding
        return runtime_import(name,globals,locals,fromlist,level)

    collector=evaluate("collector",collector_import)
    return collector.ProcessObservers,collector.read_records,evaluate("r4")
