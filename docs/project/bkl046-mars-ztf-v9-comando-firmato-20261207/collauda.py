"""Verify the installed binary and exact request without starting PixInsight."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from uuid import uuid4

HERE=Path(__file__).parent
sys.path.insert(0,str(HERE))
from avvio_produzione import NativeLaunch, EXECUTABLE, DESCRIPTOR_SHA256
from conferma import wire
package=Path("O:/BKL051-F06-bootstrap-compose-v1/package")
leaf=package/"tools/scientific_transients/native_read_locks.py"
assert sha256(leaf.read_bytes()).hexdigest()=="e87c2880ef4f089da9da8709c23080fc7a495746be3f429840193c6dfc393bca"
sys.path.insert(0,str(package))
from tools.scientific_transients.native_read_locks import NativeReadLocks

descriptor=(HERE/"descrittore.json").read_bytes()
parsed=json.loads(descriptor)
with tempfile.TemporaryDirectory(prefix="lab-avvio-",dir=HERE) as name:
    reservation=str(uuid4())
    root=Path(name)/reservation
    root.mkdir()
    scope=dict(operation=parsed["operation"],reservation=reservation,session=2)
    launch_pin=dict(bindingSha256="a"*64,entrySha256=parsed["pjsrSha256"],
        root=root.as_posix(),startupScriptSha256="b"*64)
    plan=dict(scope=scope,signedBindingSha256=launch_pin["bindingSha256"],
        launchDescriptorSha256=DESCRIPTOR_SHA256,xspd={"slot":221})
    live=dict(scope)
    class Custody:
        directory=root
        def verify_before_launch(self):
            return dict(launch_pin)

    class DeniedApplication:
        def start(self,authorize,spawn):
            assert authorize(dict(launch_pin)) is False
            return "DENIED"

    launch=NativeLaunch(plan=plan,custody=Custody(),descriptor_bytes=descriptor,
        lock_files=NativeReadLocks,read_live=lambda:dict(live),admitted=scope)
    try:
        request=launch.read_prepared_start()
        assert request["profileSlot"]==221 and request["slot"]==1
        argv=[str(EXECUTABLE),"--new=221","--automation-mode","--no-startup-scripts",
            "--no-focus-stealing","--run="+str(root/"avvio-native.js")]
        assert request["argvSha256"]==sha256(wire(argv)).hexdigest()
        assert launch.start(DeniedApplication(),authorize=lambda candidate:None,consume=None)=="DENIED"
        child=subprocess.run([sys.argv[1],str(HERE/"collauda-autorita.cjs")],
            input=wire(request),capture_output=True,timeout=10)
        assert child.returncode==0 and not child.stderr,child.stderr
        live["session"]=3
        try:
            launch.read_prepared_start()
        except ValueError as exc:
            assert str(exc)=="ZTF_LAUNCH_ADMISSION_LOST"
        else:
            raise AssertionError("admission change accepted")
        print(json.dumps({**json.loads(child.stdout), "realInstalledBinaryCustodied":True,
            "pixInsightBytes":EXECUTABLE.stat().st_size,"admissionLossRefused":True,
            "descriptorSlot":1,"profileSlot":221,"canonicalRegistryWritten":False}))
    finally:
        launch.abandon_before_launch()
