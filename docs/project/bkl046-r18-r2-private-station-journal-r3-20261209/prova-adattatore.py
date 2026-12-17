from hashlib import sha256
import json
from pathlib import Path
import secrets
import subprocess
import sys
import tempfile

root = Path(__file__).parent
def read_module(path):
    scope=dict(__file__=str(path),__name__="ordinary_integration")
    exec(compile(path.read_bytes(),str(path),"exec"),scope)
    return scope

driver=read_module(root/"diagnostica.py")
plan=json.loads(driver["verified"](root/"protocollo.json",driver["AUTHORITY"]))
pair=driver["execute"](driver["PAIR"],driver["verified"](driver["PAIR"],plan["pins"]["pair"]))
scope=pair["load_baseline"](plan["loader"])
api=scope["api"]
assert "ANCHOR_PARENT" not in api
journal=driver["execute"](root/"registro-fixture.py",driver["verified"](root/"registro-fixture.py",plan["pins"]["journalFixture"]))
helper=driver["execute"](root/"attesta.py",driver["verified"](root/"attesta.py",plan["attestation"]))
captures=[]

def launch(_scope, _token, _sids, exe, expression, work, case_dir, requested):
    assert requested=="FixtureDryRun\\Fixture" and len(expression)<16000
    with subprocess.Popen([str(exe),"-I","-S","-B","-c",expression],cwd=work,
                          stdout=subprocess.PIPE,stderr=subprocess.PIPE, close_fds=True) as process:
        stdout,stderr=process.communicate(timeout=15)
        assert not stderr,stderr.decode("utf-8","replace")
        rows=[json.loads(line) for line in stdout.splitlines()]
        captures.append(rows[1])
        return dict(childPid=process.pid,marker=stdout.decode("ascii"),
                    exitCode=process.returncode,restrictedListVerified=True)

def ordinary_context(record,challenge,pid,session,station,desktop):
    assert (station,desktop)==("FixtureDryRun","Fixture")
    assert record["station"]=="WinSta0"
    assert record["desktop"]=="Default"
    assert record["receivesInput"] is True
    assert record["session"]>0
    return record==dict(stage="userObjects",pid=pid,challenge=challenge,session=record["session"],
                        station="WinSta0",desktop="Default",receivesInput=True)

helper["verify_identity"]=ordinary_context
role,spare=(f"S-1-5-21-18533652-32417123-44882915-{10000+secrets.randbelow(1000000000)}" for _ in range(2))
assert role!=spare
with tempfile.TemporaryDirectory() as work:
    cases=journal["prove"](helper,launch,scope,None,set(),Path(sys.executable).parent,
                           Path(work),api,api["owner_sid"](),role,spare,0,"FixtureDryRun","local-adapter")
assert len(captures)==2
for case in cases["cases"]:
    case.pop("sameChildPrivateDesktop")
report=dict(reader=cases,privateStationTested=False,ordinaryProcessBridge=True,
            processRestrictionSimulated=True,journalReadUsesRealThreadRole=True,
            productionQualified=False,signatureInvoked=False)
with Path(sys.argv[1]).open("x",encoding="utf-8",newline="\n") as out:
    json.dump(report,out,sort_keys=True,indent=2)
    out.write("\n")
