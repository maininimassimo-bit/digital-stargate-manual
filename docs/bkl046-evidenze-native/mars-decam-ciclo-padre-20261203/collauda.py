from contextlib import contextmanager
from hashlib import sha256
import json
from os import getpid
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import time_ns
from uuid import uuid4

sys.path.insert(0,str(Path(__file__).parent))
from ciclo import DecamAttempt

root = Path("O:/")

def load(relative,pin,name):
    path = root/relative
    raw = path.read_bytes()
    assert sha256(raw).hexdigest() == pin
    module = type(sys)(name)
    module.__file__ = str(path)
    sys.modules[name] = module
    exec(compile(raw,str(path),"exec"),module.__dict__)
    return module

qt=load("BKL046-MARS-DECam-Qt-bifase-20261203/collauda.py","5d12feb5f6eeaead1afa803918b76c0e6ed9716c8fc20e15bc8ece3cf70d1474","qt_fixture")
pipe=load("BKL046-MARS-DECam-attesta-mailbox-20261203/pipe_locale.py","5e05286da8fc0c27782b04a3c18153adadbee86e0f273ee30dd28a0598e06a2d","pipe_candidate")
peer=load("BKL046-MARS-DECam-SPFC-pipe-20261203/attesta.py","59d53120920a94e058340020b2aed63a28b6609a1e5a06b98240b3053cb82587","peer_candidate")
launch=load("BKL046-MARS-DECam-avvio-monouso-20261203/avvio.py","18015c02b4eb04319869ef5d156faa408d1149c4d6b4491348e59cee17afd2c0","launch_candidate")
bind=load("BKL046-MARS-DECam-vincolo-tentativo-20261203/lega.py","3c98444416f0acc6edb114b3bbe1fe6375d37cc357e95a3664081b409257f408","bind_candidate")
renderer=load("BKL046-MARS-DECam-assemblaggio-profilo-20261203/assembla.py","55aa3f0b60e656797c2a3762f1f94366a53b796a07fb19131ae2cceac22f800f","renderer")
windows=load("BKL046-MARS-DECam-Gaia-preferenze-v1/custodia_preferenze.py","a42f265700132f4d679cdbcc598a2c37065c737596854e8e5ada3babb07f7bde","windows")
open_locks,_=windows.load_windows_locks(root/"BKL051-F06-bootstrap-compose-v1/package")
profile=root/"BKL046-MARS-DECam-profilo-Gaia-XSPD-20261203"
settings=(profile/"settings-candidata.json").read_bytes()
fragment=(profile/"decam-fragment.xspd").read_bytes()
plan=(root/"BKL046-MARS-DECam-ingressi-piano-20261203/piano-candidato.json").read_bytes()
with qt.identity(getpid()) as current:
    parent_facts=current.observe()

def case(mode,fixture):
    reservation=str(uuid4())
    endpoint=None
    scope=dict(reservation=reservation,operation=bind.OPERATION,session=parent_facts["session"],
               originalParentPid=getpid(),originalParentFiletime=parent_facts["creationFiletime"])
    ack=dict(status="ORIGINAL_BOUND",pid=getpid(),creationFiletime=scope["originalParentFiletime"],callerPid=102)
    grant=dict(milestone="BKL-046",reservation=reservation,operation=bind.OPERATION,guardianPid=100,
               r4ManifestSha256=bind.R4_MANIFEST,activeSha256="a"*64,originalSha256="b"*64)
    opened=False
    live=True
    events=[]

    class Owner:
        child=None
        def launch(self,args,**kwargs):
            assert endpoint and events==["listening","issued","consumed"]
            raw=(fixture/reservation/"decam-startup.js").read_bytes()
            assert json.dumps(endpoint).encode() in raw
            events.append("launch")
            self.child=subprocess.Popen([sys.executable,"-I","-S","-B","-u","-c",qt.QFILE_CLIENT,
                                         str(qt.RUNTIME),endpoint],stdin=subprocess.PIPE,**kwargs)
        def observe(self):
            code=self.child.poll()
            return dict(state="ORIGINAL_CHILD_RUNNING" if code is None else "ORIGINAL_CHILD_EXIT_OBSERVED",
                        exitCode=code,originalObjectAndChannelsPreserved=True)
    owner=Owner()

    class Listener(pipe.LocalPipe):
        def begin_accept(self):
            nonlocal opened
            super().begin_accept()
            opened=True
            events.append("listening")
        def accept(self,seconds):
            assert opened and events[-1]=="launch"
            return super().accept(seconds)

    def open_pipe(address):
        nonlocal endpoint
        endpoint=address
        return Listener(address)

    @contextmanager
    def observe_parent(**bound):
        assert bound==dict(scope=scope,ack=ack,grant=grant,guardian_pid=100)
        yield lambda candidate: candidate==scope and live

    def issue(seen,report):
        assert seen==scope and opened
        events.append("issued")
        return dict(action="START_NATIVE",operation=scope["operation"],reservation=reservation,session=scope["session"],
                    slot=221,bindingSha256=report["bindingSha256"],entrySha256=report["startupSha256"],
                    expiresMs=time_ns()//1000000+5000)

    def consume(actual,expected):
        nonlocal live
        events.append("consumed")
        assert all(actual[key]==value for key,value in expected.items())
        if mode=="lost":
            live=False
        return True

    class Parent:
        def __init__(self,wire,authenticated_peer,*,scope,invocations,assert_live,assert_profile_custody,**params):
            authenticated_peer.check_spfc(wire,"Orion")
            assert assert_profile_custody() and assert_live(scope)
            stage=dict(scope,field="Orion",invocation=invocations["Orion"])
            assert assert_live(stage)
            assert not assert_live(dict(stage,invocation="wrong"))
            assert not assert_live(dict(stage,reservation=str(uuid4())))
            events.append("peer")
            self.scope=scope
        def run(self,**limits):
            try:
                attempt.release_artifacts_after_exit()
            except ValueError as exc:
                assert str(exc)=="DECAM_ATTEMPT_ORIGINAL_EXIT_UNPROVEN"
            else:
                raise AssertionError("Released before original exit")
            if mode=="failed-parent":
                raise ValueError("FIXTURE_PROFILE_REJECTED")
            return "FIXTURE_PEER_CONFIRMED"
        def release_original(self,confirm):
            assert confirm(self.scope)
            events.append("released")

    starter=launch.DecamNativeStart(owner,check_image=lambda path,pin:path.is_file() and pin==launch.PI_HASH,
                                  open_locks=open_locks,scan_pixinsight=lambda:False)
    attempt=DecamAttempt(owner=owner,starter=starter,open_pipe=open_pipe,open_original=qt.identity,
                         make_peer=peer.OriginalPeer,make_parent=Parent,
                         observe_parent=observe_parent,assemble=bind.assemble)
    def run():
        return attempt.run(scope=scope,ack=ack,grant=grant,guardian_pid=100,
                    storage_root=fixture.as_posix(),request="test-request",invocations=dict(Orion="orion-test",M20="m20-test"),
                    plan_raw=plan,settings_raw=settings,fragment=fragment,render=renderer.render_script,
                    read=lambda path:(root/path).read_bytes(),issue_start=issue,consume_start=consume,
                    check_custody=lambda:True,check_capacity=lambda path:path.exists(),parent_inputs={})
    try:
        try:
            result=run()
            assert mode=="valid" and result=="FIXTURE_PEER_CONFIRMED"
        except ValueError as exc:
            assert {"lost":"DECAM_NATIVE_START_GUARD","failed-parent":"FIXTURE_PROFILE_REJECTED"}.get(mode)==str(exc),(mode,exc)
        if mode=="lost":
            assert owner.child is None and events==["listening","issued","consumed"]
        else:
            assert owner.child is not None and owner.child.poll() is None
            try:
                with (fixture/reservation/"decam-startup.js").open("r+b"): pass
            except OSError as exc:
                assert exc.winerror==32 or exc.errno==13
            else:
                raise AssertionError("Startup lost custody before exit")
            qt.transmit(owner.child,b"finish")
            assert owner.child.wait(timeout=5)==0
            assert attempt.release_artifacts_after_exit()==0
        try:
            run()
        except ValueError as exc:
            assert str(exc)=="DECAM_ATTEMPT_ALREADY_USED"
        else:
            raise AssertionError("Second attempt accepted")
        return dict(case=mode,events=events)
    finally:
        if owner.child:
            qt.stop(owner.child)
            owner.child.stdin.close()

before=qt.STATE.read_bytes()
with TemporaryDirectory(prefix="BKL046-ciclo-padre-",dir="O:/") as folder:
    cases=[case(mode,Path(folder)) for mode in ("valid","lost","failed-parent")]
assert qt.STATE.read_bytes()==before
print(json.dumps(dict(cases=cases,activeSha256=sha256(before).hexdigest(),realQt=True,
                      fixtureAdmission=True,scientificParentSimulated=True,nativePixInsight=False),sort_keys=True))
