from hashlib import sha256
import json
from os import getpid
from pathlib import Path
from subprocess import Popen,PIPE
import sys
from tempfile import mkdtemp

from guardian import isolated_guardian,OPERATION
from original_parent import ProcessObservers,r4

here=Path(__file__).parent
registry=Path("K:/DigitalStarGate/pixinsight-coordination-20261114-r1/state/active.json")
canonical=registry.read_bytes()

def scenario(mode):
    work=Path(mkdtemp(prefix="tmp-",dir=here))
    with isolated_guardian(work) as guardian:
        with Popen([sys.executable,"-I","-S","-B",str(here/"padre-prova.py")],stdin=PIPE,stdout=PIPE) as p:
            observer=ProcessObservers(r4.toolhelp)
            with observer.open(p.pid) as handle:
                facts=observer.sample({p.pid:handle})[p.pid]
            birth=str(facts["creationFiletime"])
            guard=guardian.bind(dict(pid=p.pid,creationFiletime=birth))
            import ctypes as ct
            lib=ct.WinDLL("kernel32",use_last_error=True)
            session=ct.c_ulong()
            assert lib.ProcessIdToSessionId(p.pid,ct.byref(session))
            scope=dict(operation=OPERATION,reservation=guardian.reservation,session=session.value,
                       originalParentPid=p.pid,originalParentFiletime=birth)
            ack=dict(status="ORIGINAL_BOUND",pid=p.pid,creationFiletime=birth,callerPid=getpid())
            grant=dict(operation=OPERATION,reservation=guardian.reservation,milestone="BKL-046",
                       guardianPid=guardian.process.pid,activeSha256=guard["acquiredSha256"],
                       originalSha256=guard["originalSha256"])
            packet=dict(state=str(guardian.registry),scope=scope,ack=ack,grant=grant,guardianPid=guardian.process.pid,wrongTitle=mode=="wrongTitle",wrongSource=mode=="wrongSource",lostAfterIntent=mode=="lostAfterIntent",wrongFrame=mode=="wrongFrame")
            p.stdin.write(json.dumps(packet).encode()+b"\n")
            p.stdin.flush()
            assert json.loads(p.stdout.readline())["status"]=="PARENT_BOUND"
            if mode=="recordDrift":
                active=guardian.registry/"active.json"
                changed=active.with_name("active-fixture.tmp")
                row=json.loads(active.read_bytes())
                row["operation"]="BKL046_FIXTURE_MUTATION"
                changed.write_bytes(json.dumps(row).encode())
                changed.replace(active)
            if mode=="earlyRelease":
                assert p.poll() is None
                guardian.send(command="RELEASE")
                assert guardian.process.wait(timeout=6)!=0
                assert (guardian.registry/"active.json").is_file()
                assert not (guardian.registry/(guardian.reservation+"-released.json")).exists()
                p.stdin.write(b"cancel\n")
            else:
                p.stdin.write(b"prepare\n")
            p.stdin.flush()
            outcome=json.loads(p.stdout.readline())
            exit_code=p.wait(timeout=15)
        assert not outcome["nativeStarted"]
        intent=work/"close-intent.json"
        assert intent.exists()==(mode in {"valid","lostAfterIntent"})
        if intent.exists():
            evidence=json.loads(intent.read_bytes())
            assert evidence["reservation"]==guardian.reservation
            assert evidence["window"]["pid"]!=p.pid and evidence["window"]["title"].startswith("DSG R4 Witness ")
            assert evidence["originalSha256"]==guard["originalSha256"]
        assert guardian.record("acquired")==guardian.acquired and guardian.record("original")==guardian.original
        if mode=="valid":
            assert outcome["status"]=="FRAME_AND_EXIT_VERIFIED" and outcome["qtChildCreated"] and outcome["windowClosed"]
            assert outcome["renderedScriptReadByWitness"] and outcome["closeOnceVerified"] and outcome["frameSha256"]==evidence["frameSha256"]
            assert not (guardian.registry/(guardian.reservation+"-released.json")).exists()
            assert exit_code==0 and guardian.release(exit_code,work)
        else:
            expected = {"wrongTitle":"PJSR_WINDOW_TITLE_NOT_FOUND","recordDrift":"DECAM_ORIGINAL_RECORD_SCOPE",
                        "wrongSource":"PJSR_REPLAY_SOURCE_REJECTED","earlyRelease":"PJSR_REPLAY_PROTOCOL","wrongFrame":"PJSR_CLOSE_FRAME",
                        "lostAfterIntent":"PJSR_WINDOW_ADMISSION"}[mode]
            assert outcome=={"status":"RETAINED","reason":expected,
                            "qtChildCreated":mode in {"wrongTitle","wrongSource","lostAfterIntent","wrongFrame"},"nativeStarted":False}
            assert exit_code==13 and (guardian.registry/"active.json").is_file()
            assert not (guardian.registry/(guardian.reservation+"-released.json")).exists()
    return dict(case=mode,retained=mode!="valid",qtChildCreated=outcome["qtChildCreated"],exitCode=exit_code,
                ordinaryWitnessClose=outcome.get("windowClosed",False),closeIntentPresent=intent.exists(),
                closeReplayRejected=outcome.get("closeOnceVerified",False),scriptReadVerified=outcome.get("renderedScriptReadByWitness",False),originalRecordsPreserved=True,isolatedReleaseObserved=mode=="valid")
rows=[scenario(n) for n in ("valid","recordDrift","wrongTitle","wrongSource","earlyRelease","wrongFrame","lostAfterIntent")]
assert registry.read_bytes()==canonical
evidence={"schema":"BKL046_MARS_PJSR_R4_BOUND_CLOSE_REPLAY_V1","cases":rows,
          "actualR4GuardianCodeUsed":True,"isolatedRegistry":True,
          "nativePjsrVerified":False,"canonicalRegistryUnchanged":True,"pixInsightStarted":False}
raw=(json.dumps(evidence,indent=2,sort_keys=True)+"\n").encode()
with Path(sys.argv[1]).open("xb") as f:
    f.write(raw)
print(sha256(raw).hexdigest())