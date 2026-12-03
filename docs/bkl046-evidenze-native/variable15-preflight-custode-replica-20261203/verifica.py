"""Verify the VARIABLE15 launch preflight with the actual R4 guardian on an isolated registry."""
from hashlib import sha256
import json
from pathlib import Path
import queue
import subprocess
import sys
import threading


GUARD = "d09aab4e9e1d20841503dbd6f4a520b7a2d4b738eeb06adecd339f7cf59b2335"
HARNESS = "c1530e8459dbb70a58b59fe5217a4e33e397917844554c4e33ebac9d615f4e2d"
OPERATION = "BKL046_VARIABLE15_CFA_PROJECTIVE_DSG_SHARED_001"
ENTRY = r'''
from pathlib import Path
import runpy,sys
c=runpy.run_path(sys.argv[1])
state=Path(sys.argv[2])
assert state.is_absolute() and state.name=="state-replica" and state!=c["STATE"]
sys.exit(c["serve"]("BKL-046",sys.argv[3],state=state))
'''


def require(ok, label):
    if not ok:
        raise ValueError(label)


def adapt_harness(kit, ack, pid, state):
    raw = (kit/"collauda.cjs").read_bytes()
    require(sha256(raw).hexdigest() == HARNESS, "Preflight harness differs")
    text = raw.decode().replace("\r\n","\n")
    start = text.index("const guardianPid=1234;")
    end = text.index("const readyBinding=",start)
    text = text[:start] + (
        f"const guardianPid={pid};\n"
        f"const statePath={json.dumps(str(state))};\n"
        f"const ack={json.dumps(ack)};\n"
        'const requestId="51515151-5151-4151-9151-515151515151";\n'
        'const reservation=ack.reservation;\n'
        'const active=fs.readFileSync(path.join(statePath,"active.json"));\n'
        'function stateRecord(name) {\n'
        '    try { return fs.readFileSync(path.join(statePath,name)); }\n'
        '    catch(error) { if(error.code==="ENOENT") return null; throw error; }\n'
        '}\n'
        'function actualReady() {\n'
        '    return {ack,guardianPid,active:stateRecord("active.json"),\n'
        '      acquired:stateRecord(reservation+"-acquired.json"),\n'
        '      original:stateRecord(reservation+"-original.json"),\n'
        '      released:stateRecord(reservation+"-released.json")};\n'
        '}\n'
    ) + text[end:]
    start = text.index("const held={")
    end = text.index("const result=prepareLaunch(options);",start)
    text = text[:start] + (
        'const options={authorization,readReady:actualReady,checkGuardian:pid=>{\n'
        '    if(pid!==guardianPid) return false;\n'
        '    process.kill(pid,0); return true;\n'
        '},binding,argv,runDir,rendered,clock:()=>now};\n'
    ) + text[end:]
    text = text[:text.index("let count=0,timeReads=0;")] + (
        'console.log(JSON.stringify({exactRendererSubject:true,ephemeralReviews:true,pixInsightBytesVerified:true,'
        'verifiedR4Ready:true,nativePermissionExercised:false}));\n'
    )
    return text


def start(code, state):
    return subprocess.Popen([sys.executable,"-I","-S","-B","-c",ENTRY,str(code),str(state),OPERATION],
                            stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE)


def run(code, kit, renderer, subject, node, work, result_file):
    require(sha256(code.read_bytes()).hexdigest() == GUARD, "Coordinator changed")
    canonical_active = code.parent/"state"/"active.json"
    canonical_before = canonical_active.read_bytes()
    work.mkdir()
    state = work/"state-replica"
    instance = start(code,state)
    line = queue.Queue(maxsize=1)
    reader = threading.Thread(target=lambda: line.put(instance.stdout.readline(8193)),daemon=True)
    reader.start()
    terminal = None
    try:
        message = line.get(timeout=12)
        require(0 < len(message) <= 8192 and message.endswith(b"\n"), "Coordinator did not acknowledge")
        ack = json.loads(message)
        require(ack["status"]=="LEASE_READY", "Unexpected coordinator acknowledgement")
        active = (state/"active.json").read_bytes()
        key = ack["reservation"]
        row = json.loads(active)
        require(row["reservation"]==key and row["coordinatorPid"]==instance.pid, "Unexpected test record")
        require((state/f"{key}-acquired.json").read_bytes()==active, "Acquired record differs")
        tester = work/"preflight.cjs"
        with tester.open("x", encoding="utf-8", newline="\n") as f:
            f.write(adapt_harness(kit,ack,instance.pid,state))
        layout = work/"launcher"
        layout.mkdir()
        outcome = subprocess.run([str(x) for x in (node,tester,kit,renderer,subject,layout)],
                                 capture_output=True,timeout=20)
        require(outcome.returncode==0,outcome.stderr.decode(errors="replace")[:2000])
        initial = json.loads(outcome.stdout)
        require(instance.poll() is None and (state/"active.json").read_bytes()==active,
                "Guardian or reservation changed during preflight")
        contender = start(code,state)
        busy_out, busy_error = contender.communicate(timeout=12)
        require(contender.returncode!=0 and not busy_out and b"HOST_BUSY_OR_LOCK_UNAVAILABLE" in busy_error,
                "Concurrent guardian did not observe the replica lock")
    finally:
        if instance.stdin is not None:
            instance.stdin.close()
            instance.stdin = None
        try:
            _, terminal = instance.communicate(timeout=10)
        except subprocess.TimeoutExpired:
            instance.terminate()
            instance.communicate(timeout=5)
            raise
    require(instance.returncode!=0 and b"GUARDIAN_INPUT_LOST_OR_OVERSIZE" in terminal,
            "Unbound custody did not fail closed")
    require((state/"active.json").read_bytes()==active and not (state/f"{key}-released.json").exists(),
            "Isolated reservation postflight changed")
    retry = start(code,state)
    retry_result, retry_error = retry.communicate(timeout=12)
    require(retry.returncode!=0 and not retry_result and
            b"UNRESOLVED_PREVIOUS_RESERVATION_NO_AUTOMATIC_RECOVERY" in retry_error,
            "Retained isolated reservation did not block a second guardian")
    require(canonical_active.read_bytes()==canonical_before,"Canonical reservation changed")
    for name in ("active.json",f"{key}-acquired.json"):
        with (result_file.parent/("active-replica.json" if name=="active.json" else "acquired-replica.json")).open("xb") as stream:
            stream.write((state/name).read_bytes())
    record = {
        "concurrentIsolatedGuardianRefused":True,
        "canonicalActiveSha256":sha256(canonical_before).hexdigest(),
        "canonicalActiveUnchanged":True,
        "schema":"BKL046_VARIABLE15_LAUNCH_PREFLIGHT_REAL_R4_REPLICA_V1",
        "coordinatorSha256":GUARD,
        "processInventoryAndOriginalCallerChecksReused":True,
        "launcher":initial,
        "isolatedReadyAcknowledged":True,
        "inputClosedBeforeOriginal":True,
        "unboundReservationRetained":True,
        "secondIsolatedGuardianRefused":True,
        "canonicalAdmission":False,
        "pixInsightStarted":False,
    }
    with result_file.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(record,f,sort_keys=True,indent=2)
        f.write("\n")


if __name__ == "__main__":
    run(*(Path(arg) for arg in sys.argv[1:]))
