from hashlib import sha256
import json
from os import getpid
from pathlib import Path
import subprocess
import sys
from tempfile import mkdtemp
from time import time_ns
from uuid import uuid4

sys.path.insert(0,str(Path(__file__).parent))
from avvio import DecamNativeStart,FRAGMENT,OPERATION,PI_HASH
source=Path("O:/BKL046-MARS-DECam-Gaia-preferenze-v1/custodia_preferenze.py")
raw=source.read_bytes()
assert sha256(raw).hexdigest()=="a42f265700132f4d679cdbcc598a2c37065c737596854e8e5ada3babb07f7bde"
namespace={"__file__":str(source),"__name__":"windows_custody"}
exec(compile(raw,str(source),"exec"),namespace)
locks,_=namespace["load_windows_locks"](Path("O:/BKL051-F06-bootstrap-compose-v1/package"))
fragment=Path("O:/BKL046-MARS-DECam-profilo-Gaia-XSPD-20261203/decam-fragment.xspd").read_bytes()
assert sha256(fragment).hexdigest()==FRAGMENT
state=Path("K:/DigitalStarGate/pixinsight-coordination-20261114-r1/state/active.json")
before=state.read_bytes()
program=b"#engine v8\n// offline witness input\n"
output=sha256(program).hexdigest()

class Owner:
    process=None
    def launch(self,argv,**kwargs):
        self.argv=argv
        self.process=subprocess.Popen(
            [sys.executable,"-I","-S","-B","-c",
             "import hashlib, pathlib, sys;print(hashlib.sha256(pathlib.Path(sys.argv[1]).read_bytes()).hexdigest())",
             argv[-1].split("=",1)[1]],**kwargs)

def trial(root,case):
    directory=root/str(uuid4())
    directory.mkdir()
    owner=Owner()
    calls=[]
    image=lambda path,pin:pin==PI_HASH and path.is_file()
    launcher=DecamNativeStart(owner,check_image=image,open_locks=locks,scan_pixinsight=lambda:case=="pi-visible")
    scope=dict(operation=OPERATION,session=2,originalParentPid=getpid(),reservation=directory.name)
    report=dict(bindingSha256="a"*64,startupSha256=output)
    permit=dict(action="START_NATIVE",operation=OPERATION,reservation=directory.name,session=2,slot=221,
                bindingSha256=report["bindingSha256"],entrySha256=output,
                expiresMs=time_ns()//1000000+(-1 if case=="expired" else 60000))
    if case=="wrong-entry": permit["entrySha256"]="0"*64
    def authenticate(actual,wanted):
        calls.append(wanted["entrySha256"])
        assert actual==permit and wanted["entrySha256"]==output
        return case!="not-authorized"
    def observe(candidate):
        assert candidate==scope
        return case!="lost-after-permit" or not calls
    def run():
        return launcher.start(scope=scope,directory=directory,payload=program,fragment=fragment,render_report=report,
           permit=permit,authenticate_start=authenticate,observe=observe,check_custody=lambda:True,
           check_capacity=lambda path:case!="low-capacity" and path==directory)
    try:
        try:
            result=run()
        except ValueError as exc:
            wanted={"expired":"DECAM_NATIVE_START_LAST_FENCE","wrong-entry":"DECAM_NATIVE_START_PERMIT",
                    "not-authorized":"DECAM_NATIVE_START_AUTHORITY","lost-after-permit":"DECAM_NATIVE_START_GUARD",
                    "pi-visible":"DECAM_NATIVE_START_LAST_FENCE","low-capacity":"DECAM_NATIVE_START_GUARD"}
            assert str(exc)==wanted.get(case),(case,exc)
            assert owner.process is None and not list(directory.iterdir())
        else:
            assert case=="witness" and result["entrySha256"]==output and owner.process is not None
            try:
                with (directory/"decam-startup.js").open("r+b"): pass
            except OSError as exc:
                assert exc.winerror==32 or exc.errno==13
            else:
                raise AssertionError("Windows accepted write to the startup under custody")
            assert owner.process.wait(timeout=5)==0
            assert (directory/"native-stdout.log").read_text().strip()==output
        assert len(calls)==int(case in ("witness","not-authorized","lost-after-permit"))
        try:
            run()
        except ValueError as exc:
            assert str(exc)=="DECAM_NATIVE_START_CONSUMED"
        else:
            raise AssertionError("Start retry accepted")
        return {"case":case,"permitCalls":len(calls),"witnessStarted":owner.process is not None}
    finally:
        if owner.process is not None:
            owner.process.wait(timeout=5)
        launcher.release_original(lambda original:original.process is None or original.process.poll() is not None)
        for name in ("decam-startup.js","decam-fragment.xspd","native-stdout.log","native-stderr.log"):
            (directory/name).unlink(missing_ok=True)
        if (directory/"tmp").exists(): (directory/"tmp").rmdir()
        directory.rmdir()

root=Path(mkdtemp(prefix="BKL046-start-once-fixture-",dir="O:/"))
try:
    cases=[trial(root,case) for case in ("witness","expired","wrong-entry","not-authorized","lost-after-permit","pi-visible","low-capacity")]
finally:
    root.rmdir()
assert state.read_bytes()==before
print(json.dumps(dict(cases=cases,realWin32Locks=True,syntheticAuthority=True,pixInsightStarted=False,
                      canonicalAdmissionRequested=False,activeSha256=sha256(before).hexdigest()),sort_keys=True))