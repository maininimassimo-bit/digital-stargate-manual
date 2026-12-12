from hashlib import sha256
import json
import os
from pathlib import Path
import sys
import types

import padre_nativo as p
from r4_snapshot import read_sources,load_verified

registry=Path("K:/DigitalStarGate/pixinsight-coordination-20261114-r1/state/active.json")
previous=registry.read_bytes()
def reject(run,code):
    try:
        run()
    except ValueError as exc:
        assert str(exc)==code,exc
    else:
        raise AssertionError(code)

sources=read_sources()
sys.modules["guardian_binding"]=types.ModuleType("hostile_cached_binding")
sys.modules["collect_guardian_binding"]=types.ModuleType("hostile_cached_collector")
observers,records,r4=load_verified(sources)
assert records.__module__=="pjsr_checked_collector"
assert records.__globals__["record"].__module__=="pjsr_checked_binding"
assert observers.__module__=="pjsr_checked_collector"
reject(lambda:load_verified({**sources,"binding":sources["binding"]+b" "}),"PJSR_R4_PIN:binding")
reject(lambda:load_verified({**sources,"collector":sources["collector"]+b" "}),"PJSR_R4_PIN:collector")
assert r4.scan_pixinsight()==[]
assert p.load("parent")["ProcessObservers"].__module__=="pjsr_checked_collector"

os.environ["COMPUTERNAME"]="UNTRUSTED-WITNESS"
assert p.load("preflight")["inspect"]()["pixInsightCount"]==0

events=[]
now=100_000
def check():
    events.append("lease")
    return True
def expire():
    events.append("expiry")
    return now*1_000_000
def idle():
    events.append("scan")
    return []
def spawn():
    events.append("create")
    return "synthetic call boundary"
p.time_ns=expire
assert p.start_boundary(check,idle,now+1,spawn)=="synthetic call boundary"
assert events==["lease","scan","lease","expiry","create"]

events.clear()
reject(lambda:p.start_boundary(check,lambda:[123],now+1,spawn),"PJSR_PARENT_OTHER_PIXINSIGHT_PRESENT")
assert events==["lease"]

# Force the second lease observation to cross the permit deadline.
events.clear()
seen=0
def slow_lease():
    global seen,now
    seen+=1
    if seen==2:
        now+=5
    return check()
expires=now+1
reject(lambda:p.start_boundary(slow_lease,idle,expires,spawn),"PJSR_PARENT_PERMIT_EXPIRED")
assert events==["lease","scan","lease","expiry"]
assert registry.read_bytes()==previous

result=dict(schema="BKL046_PJSR_ARB_START_AND_SNAPSHOT_REPLAY_V1",cachedModulesIgnored=True,
            alteredSnapshotRejected=True,realHostIndependentOfEnvironment=True,
            observedConcurrentPixInsightRejectedBeforeCreate=True,expiryRecheckedAfterLastLease=True,
            canonicalRegistryUnchanged=True,pixInsightStarted=False)
raw=(json.dumps(result,sort_keys=True,indent=2)+"\n").encode()
with Path(sys.argv[1]).open("xb") as file:
    file.write(raw)
print(sha256(raw).hexdigest())
