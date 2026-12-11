from hashlib import sha256
import datetime as dt
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import time

ROOT=Path(__file__).resolve().parent
os.environ.setdefault("PYTHONUTF8","1")
A=runpy.run_path(str(ROOT/"ancora-budget.py"))
PINS = {
    "native_run_budget.py":"b55b5c9f81b801274c6f1913c4f6e36da4914460107e3a85d4f79eee2e53e193",
    "native_scoped_budget.py":"711f765f36f99c818e178a4ec60018ae503970cd9cc24b3144f6072afd7d9785",
}


def need(ok, message):
    if not ok:
        raise ValueError(message)


def original_budget():
    env={"__name__":"fixture","require":need}
    drop={"from tools.pixinsight.local_pilot.broker import require",
          "from tools.scientific_transients.native_run_budget import LiveNativeBudget,_monotonic,_wall"}
    for leaf,pin in PINS.items():
        raw=(ROOT/"fonti"/leaf).read_bytes()
        need(sha256(raw).hexdigest()==pin,leaf)
        text="\n".join(line for line in raw.decode().splitlines() if line not in drop)
        exec(compile(text,leaf,"exec"),env)
    return env["LiveScopedNativeBudget"]


def refuse(check,reason):
    try:
        check()
    except ValueError as error:
        need(str(error)==reason,(reason,str(error)))
        return reason
    raise AssertionError("Unexpected success")


SCOPE=dict(operation="f"*32,reservation="ea2a08ea-c95c-44d3-b961-52aa8bf1b9d2",
           guardian=(42,"134398481352154997"),reviewed_seconds=60)


def model():
    first=101123456789
    wall=dt.datetime(2026,12,8,7,0,13,456789,tzinfo=dt.timezone.utc)
    state=dict(now=first,utc=wall)
    def counter():
        return state["now"]
    def wall_clock():
        return state["utc"]

    states={}
    states["fractional_original_precision_failure"]=refuse(lambda:original_budget()(
        60,monotonic=lambda:first/10**9,wall=wall_clock),"NATIVE_BUDGET_PRECISION")
    anchor=A["capture"](**SCOPE,monotonic_ns=counter,wall=wall_clock)
    need(anchor.origin_ns<=first<anchor.origin_ns+10**9,"Conservative origin rounded up")
    packet=anchor.packet()
    states["fractional_anchor_refused"]=refuse(lambda:A["from_packet"](
        dict(packet,originNs=str(first)),**SCOPE),"R4_BUDGET_ANCHOR_CONSERVATIVE_COUNTER_GRID")
    states["wrong_scope"]=refuse(lambda:A["from_packet"](dict(packet,operation="0"*32),**SCOPE),
                                 "R4_BUDGET_ANCHOR_ORIGINAL_SCOPE")
    states["changed_duration"]=refuse(lambda:A["from_packet"](dict(packet,seconds=61),**SCOPE),
                                       "R4_BUDGET_ANCHOR_REVIEWED_DURATION")
    states["wrong_counter_type"]=refuse(lambda:A["from_packet"](dict(packet,originNs=first),**SCOPE),
                                         "R4_BUDGET_ANCHOR_COUNTER_ENCODING")
    states["pid_type_alias"]=refuse(lambda:A["from_packet"](dict(packet,guardian=[42.0,SCOPE["guardian"][1]]),**SCOPE),
                                    "R4_BUDGET_ANCHOR_ORIGINAL_SCOPE")
    state.update(now=first+30*10**9,utc=wall+dt.timedelta(seconds=30))
    budget=A["attach_to_parent"](A["from_packet"](packet,**SCOPE),original_budget(),
                                monotonic_ns=counter,wall=wall_clock)
    need(budget.origin_monotonic==anchor.origin_ns/10**9 and budget.deadline_utc=="2026-12-08T07:01:13Z","Fresh origin substituted")
    states["parent_after_delay_kept_deadline"]=True
    state.update(now=first+31*10**9,utc=wall-dt.timedelta(seconds=1))
    states["parent_wall_rollback"]=refuse(budget.require_running,"NATIVE_BUDGET_CLOCK_REVERSED")
    states["guardian_wall_rollback"]=refuse(lambda:anchor.left_ns(counter(),wall_clock()),"R4_BUDGET_ANCHOR_LIVE_UTC")
    state.update(now=first+30*10**9,utc=wall+dt.timedelta(seconds=30))
    watch=A["GuardianObserver"](anchor,monotonic_ns=counter,wall=wall_clock)
    need(watch.remaining_ns()>0,"Live custodian")
    state.update(now=first+31*10**9,utc=wall+dt.timedelta(seconds=29))
    states["guardian_partial_wall_rollback"]=refuse(watch.remaining_ns,"R4_BUDGET_ANCHOR_CLOCK_REVERSED")
    state.update(now=first+32*10**9,utc=wall+dt.timedelta(seconds=32))
    states["guardian_rollback_sticky"]=refuse(watch.remaining_ns,"R4_BUDGET_ANCHOR_CLOCK_REVERSED")
    state.update(now=first+30*10**9,utc=wall+dt.timedelta(seconds=61))
    states["wall_expired_first"]=refuse(lambda:A["attach_to_parent"](anchor,original_budget(),
        monotonic_ns=counter,wall=wall_clock),"R4_BUDGET_ANCHOR_EXPIRED_BEFORE_PARENT")
    state.update(now=first+61*10**9,utc=wall+dt.timedelta(seconds=20))
    states["monotonic_expired_first"]=refuse(lambda:A["attach_to_parent"](anchor,original_budget(),
        monotonic_ns=counter,wall=wall_clock),"R4_BUDGET_ANCHOR_EXPIRED_BEFORE_PARENT")
    return states


CHILD = r"""
import json,sys,time,runpy
script, phase=sys.argv[1:]
h=runpy.run_path(script)
packet=json.loads(sys.stdin.buffer.readline())
anchor=h["A"]["from_packet"](packet,**h["SCOPE"])
if phase=="expired":
    print(h["refuse"](lambda:h["A"]["attach_to_parent"](anchor,h["original_budget"]()),
        "R4_BUDGET_ANCHOR_EXPIRED_BEFORE_PARENT"))
else:
    b=h["A"]["attach_to_parent"](anchor,h["original_budget"]())
    print(json.dumps(dict(sameOrigin=b.origin_monotonic==anchor.origin_ns/10**9,
          deadline=b.deadline_utc,remainingBelowReviewed=0<anchor.left_ns(time.monotonic_ns(),h["A"]["utc_now"]())<anchor.seconds*10**9)))
"""


def multiclock():
    scope=dict(SCOPE,reviewed_seconds=5)
    # This operation has a separate fixture configuration from the fixed model.
    child_code=CHILD.replace('anchor=h["A"]["from_packet"](packet,**h["SCOPE"])',
                            'anchor=h["A"]["from_packet"](packet,**dict(h["SCOPE"],reviewed_seconds=5))')
    a=A["capture"](**scope)
    raw=(json.dumps(a.packet(),separators=(",",":"))+"\n").encode()
    bridged=subprocess.run(["node","-e","const fs=require('node:fs'); const p=JSON.parse(fs.readFileSync(0,'utf8')); process.stdout.write(JSON.stringify(p)+'\\n');"],
                           input=raw,check=True,capture_output=True,timeout=4).stdout
    need(bridged==raw,"Node changed anchor bytes")
    time.sleep(0.7)
    live=subprocess.run([sys.executable,"-I","-S","-B","-c",child_code,__file__,"live"],
                        input=bridged,check=True,capture_output=True,timeout=4)
    seen=json.loads(live.stdout)
    need(seen==dict(sameOrigin=True,deadline=a.wall_deadline.strftime("%Y-%m-%dT%H:%M:%SZ"),remainingBelowReviewed=True),
         "Cross-process deadline shifted")
    wait=max(0,a.left_ns(time.monotonic_ns(),A["utc_now"]())/10**9+0.2)
    time.sleep(wait)
    dead=subprocess.run([sys.executable,"-I","-S","-B","-c",child_code,__file__,"expired"],
                       input=bridged,check=True,capture_output=True,timeout=4)
    need(dead.stdout.decode().strip()=="R4_BUDGET_ANCHOR_EXPIRED_BEFORE_PARENT","Late parent accepted")
    return dict(pythonNodePythonWireExact=True,delayedParentKeptOrigin=True,expiredParentRefused=True)


def main(report):
    result=dict(schema="BKL046_R17_SHARED_BUDGET_ANCHOR_REPLICA_V1",model=model(),live=multiclock(),
                originalBudgetSourcePins=PINS,wireAuthenticatedByThisTool=False,canonicalRegistryAccesses=0,
                nativeAdmissionRequested=False,pixInsightStarted=False)
    with report.open("x",encoding="utf-8") as file:
        json.dump(result,file,sort_keys=True,indent=2)
        file.write("\n")
    print(json.dumps(result,sort_keys=True))


if __name__=="__main__":
    main(Path(sys.argv[1]))
