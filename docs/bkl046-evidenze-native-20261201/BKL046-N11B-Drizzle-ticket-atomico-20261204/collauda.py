from hashlib import sha256
import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import time


HERE = Path(__file__).resolve().parent
BASE = HERE.parent
PREP = BASE/"BKL046-N11B-Drizzle-console-visibile-20261204"/"prepara.py"
PREP_PIN = "21097d5793f7c489623c39793b0e5826463013a19b5ba3e51f9ab0eee686c471"
MANIFEST = Path("K:/DigitalStarGate/pixinsight-coordination-20261114-r1/MANIFEST-R4.json")
CHILD = """
import json, sys, time
from pathlib import Path
stage = Path(sys.argv[1])
target = stage/'ticket.json'
print('READY',flush=True)
limit = time.monotonic()+10
while not target.exists():
    if time.monotonic()>=limit:
        raise TimeoutError()
    time.sleep(.005)
raw = target.read_bytes()
print(json.dumps({'mode':json.loads(raw)['mode'],'matches':raw.hex()==sys.argv[2]}))
"""


def need(ok):
    if not ok:
        raise AssertionError("Unexpected ticket publication outcome")


def main():
    need(sha256(PREP.read_bytes()).hexdigest() == PREP_PIN)
    prepare = runpy.run_path(str(PREP))
    libs = prepare["load"](Path("O:/BKL046-ACS-WFC-runtime-7.2.0"))
    module = runpy.run_path(str(HERE/"pubblica.py"))
    publish = module["publish"]
    unconfirmed = module["PublicationUnconfirmed"]
    scenarios = []

    with tempfile.TemporaryDirectory(prefix="N11B-ticket-",dir="O:/") as scratch:
        root = Path(scratch)
        seed = root/"seed"
        seed.mkdir()
        _, _, original_records, _, _ = prepare["fixture"](seed, MANIFEST, libs)
        raw = (seed/"ticket.json").read_bytes()
        need(json.loads(raw)["mode"] == "REPLICA")

        def stage(name):
            path = root/name
            path.mkdir()
            return path

        def no_pending(path):
            need(not list(path.glob("*.pending")))

        good = stage("good")
        calls = 0

        def verify_before_rename():
            nonlocal calls
            calls+=1
            if calls == 2:
                need(not (good/"ticket.json").exists())
                staged = list(good.glob("*.pending"))
                need(len(staged)==1 and staged[0].read_bytes()==raw)
                time.sleep(.06)

        with subprocess.Popen([sys.executable,"-I","-S","-B","-u","-c",CHILD,str(good),raw.hex()],
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, close_fds=True) as child:
            try:
                need(child.stdout.readline().strip()=="READY")
                target=publish(good,raw,verify_before_rename,time.monotonic()+8)
                out,err=child.communicate(timeout=10)
                need(child.returncode==0 and not err and json.loads(out)=={"mode":"REPLICA","matches":True})
                need(calls==3 and target.read_bytes()==raw)
            finally:
                if child.poll() is None:
                    child.kill()
                    child.wait(timeout=5)
        no_pending(good)
        scenarios.append("consumerSawOnlyCompleteTicket")

        collision=stage("collision")
        existing=collision/"ticket.json"
        existing.write_bytes(b"existing")
        try:
            publish(collision,raw,lambda:None,time.monotonic()+8)
        except FileExistsError:
            need(existing.read_bytes()==b"existing")
            no_pending(collision)
        else:
            need(False)
        scenarios.append("existingTicketPreserved")

        for mode, step, error in (("registryChangedBeforeRename",2,ValueError),
                                  ("handleChangedAfterRename",3,unconfirmed)):
            path=stage(mode)
            checks=0
            def verify():
                nonlocal checks
                checks+=1
                if checks==step:
                    raise ValueError("Original observation changed")
            try:
                publish(path,raw,verify,time.monotonic()+8)
            except error:
                target=path/"ticket.json"
                if step==2:
                    need(not target.exists())
                else:
                    need(target.read_bytes()==raw)
                no_pending(path)
            else:
                need(False)
            scenarios.append(mode)

        late=stage("late")
        try:
            publish(late, raw,lambda:None,time.monotonic()-1)
        except TimeoutError:
            need(not list(late.iterdir()))
        else:
            need(False)
        scenarios.append("expiredBeforeWrite")
        need((seed/"state"/"active.json").read_bytes()==original_records[0])

    result=dict(schema="BKL046_N11B_ATOMIC_TICKET_WINDOWS_REPLICA_V1",preparerSha256=PREP_PIN,
                scenarios=scenarios,consumerProcess="Python Windows",publicationVolume="O:",
                ticketMode="REPLICA",canonicalAdmission=False,processEvidenceCallbacksSimulated=True,
                pixInsightLaunches=0,scientificClosures=0)
    with Path(sys.argv[1]).open("x",encoding="utf-8",newline="\n") as out:
        json.dump(result,out,sort_keys=True,indent=2)
        out.write("\n")
    print(json.dumps(result,sort_keys=True))


if __name__=="__main__":
    main()