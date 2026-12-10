"""Verify the boot protocol with independently launched ordinary Windows witnesses."""
from contextlib import contextmanager
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
from uuid import uuid4


ROOT=Path(__file__).resolve().parent
BOOT=runpy.run_path(str(ROOT/"ponte-avvio.py"))
CHANNEL=BOOT["load_channel"]()


def witness(nonce,pid,created,mode):
    with CHANNEL["accept_config"](nonce,int(pid),created,fixture=True) as (wire,ready):
        config=json.loads(wire)
        assert config["nonce"]==nonce and len(config["proof"])==110000
        facts=CHANNEL["channel"]()["identity"](os.getpid())
        ready(facts)
        if mode=="repeat-ready":
            try:
                ready(facts)
            except ValueError as error:
                assert str(error)=="DECAM_CONTROLLER_BOOT_READY"
            else:
                raise AssertionError("Repeated readiness accepted")


def exercise(sid,mode):
    nonce=uuid4().hex
    process=None

    @contextmanager
    def start(current,server,created):
        nonlocal process
        assert current==nonce
        command=[sys.executable,"-I","-S","-B",__file__,"witness",current,str(server),created,mode]
        process=subprocess.Popen(command,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
        yield os.getpid() if mode=="wrong-child" else process.pid

    try:
        seen=CHANNEL["exchange_config"]({"nonce":nonce,"proof":"a"*110000},user_sid=sid,
                                        start=start,fixture=True)
    except ValueError as error:
        assert mode=="wrong-child" and str(error)=="PJSR_BROKER_PIPE_PEER_PID"
    else:
        assert mode!="wrong-child" and seen["pid"]==process.pid and seen["pid"]!=os.getpid()
    finally:
        if process is not None:
            with process:
                try:
                    output,error=process.communicate(timeout=10)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.communicate()
                    raise
                assert not output
                if mode=="wrong-child":
                    assert process.returncode!=0
                else:
                    assert process.returncode==0,error


if __name__=="__main__":
    if sys.argv[1]=="witness":
        witness(*sys.argv[2:])
    else:
        sid=sys.argv[1]
        exercise(sid,"repeat-ready")
        exercise(sid,"wrong-child")
        result=subprocess.run([sys.executable,"-I","-S","-B",ROOT/"ingresso.py",
                               uuid4().hex,str(os.getpid()),"1"],capture_output=True,timeout=8)
        assert result.returncode==13 and result.stderr.strip()==b"DECAM_CONTROLLER_ENTRY_CONTEXT"
        print(json.dumps({"actualWin32BootPipe":True,"separateProcess":True,
                          "configurationPayloadBytes":110000,"matchedProcessAndReadiness":True,
                          "unexpectedProcessRefused":True,"secondReadyRefused":True,
                          "elevatedEntrypointRefusedReplica":True,"uacRequested":False,
                          "actualElevatedStart":False,"serviceStarted":False,
                          "canonicalAdmissionRequested":False,"pixInsightStarted":False},indent=2))
