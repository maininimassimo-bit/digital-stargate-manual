"""Read-only preflight of the pinned VM runtime from the intended Windows token."""
import ctypes as ct
from ctypes import wintypes as w
from hashlib import sha256
import json
from pathlib import Path
import os
import subprocess
import sys

SCIENCE=Path("O:/BKL046-MARS-ZTF-V9-Orientation-Plan-Bridge-20261207/launcher")
PROBE=Path("O:/BKL046-MARS-ZTF-V9-Sonda-Permesso-Conservato-20261207")
sys.path.insert(0,str(SCIENCE))
from capacita_avvio import inspect_capacity
from fonte_r4 import identity
from ingresso_padre import local_facts
sys.path.insert(0,str(PROBE))
from custodia_profilo import ProfileCustody
from verifica import OPERATION

R4=Path("K:/DigitalStarGate/pixinsight-coordination-20261114-r1")
PINS={"coordinator.py":"d09aab4e9e1d20841503dbd6f4a520b7a2d4b738eeb06adecd339f7cf59b2335",
      "MANIFEST-R4.json":"61d38f0160ba2650cea167e7e1a5fbe5af1d4b448ddc085f2f8845f36e7a4150",
      "CURRENT.json":"da446f4272522fd192f6de3dab61fb63b22a0f4f8491772ae4475ca0cb2518dd",
      "original-parent-adapter.cjs":"2fe08ef35c126f97b9fce3e382070acf21070ebe8c76fcf5519dc393024464a2"}

def scm_access(mask):
    api=ct.WinDLL("advapi32",use_last_error=True)
    scm=api.OpenSCManagerW
    scm.argtypes=(w.LPCWSTR,w.LPCWSTR,w.DWORD)
    scm.restype=w.HANDLE
    close=api.CloseServiceHandle
    close.argtypes=(w.HANDLE,)
    close.restype=w.BOOL
    handle=scm(None,None,mask)
    if not handle:
        return ct.get_last_error()
    close(handle)
    return 0


def main():
    assert os.environ.get("COMPUTERNAME","").upper()=="DSG-SHARED"
    assert OPERATION=="BKL046_MARS_ZTF_ORIENTATION_ONLY"
    release={}
    for leaf,pin in PINS.items():
        raw=(R4/leaf).read_bytes()
        assert sha256(raw).hexdigest()==pin
        release[leaf]=raw
    coordinator={"__file__":str(R4/"coordinator.py"),"__name__":"read_only_r4"}
    exec(compile(release["coordinator.py"],coordinator["__file__"],"exec"),coordinator)
    authorization=coordinator["Lease"]("BKL-046",OPERATION)
    assert authorization.record["operation"]==OPERATION and authorization.handle is None
    samples=[]
    for _ in range(3):
        try:
            with coordinator["original_caller"]() as guard:
                assert guard()>0
                running=coordinator["scan_pixinsight"]()
            samples.append(dict(callerVerified=True,pixInsightCount=len(running)))
        except subprocess.CalledProcessError as exc:
            last=(exc.stderr or "").strip().splitlines()[-1:]
            samples.append(dict(callerVerified=False,reason=last))
    facts=local_facts()
    profile=Path.home()/"AppData/Roaming/Pleiades"
    assert identity(profile/"core-001-pxi.settings")[3]>0
    slots={}
    for slot in (221,222):
        entry=ProfileCustody(profile,dict(reservation=authorization.record["reservation"],session=facts["session"]),slot)
        entry.assert_before_launch()
        slots[str(slot)]=True
    state=R4/"state"
    capacity=inspect_capacity(Path(__file__).parent,state)
    existing=((state/"active.json").is_file())
    sys.stdout.buffer.write(json.dumps(dict(host="DSG-SHARED",session=facts["session"],samples=samples,
        activeAtRead=existing,hostLockPresent=(state/"host.lock").is_file(),manifestPinsVerified=True,
        slotsAvailable=slots,existingDefaultProfileConfirmed=True,capacity=capacity,scmConnect=scm_access(1),scmCreateHandle=scm_access(3),
        admissionRequested=False,registryWritten=False,pixInsightStarted=False)).encode())


if __name__=="__main__":
    main()
