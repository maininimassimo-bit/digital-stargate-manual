"""Exercise the signed channel with the differential launcher and a real witness."""

from contextlib import ExitStack
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import monotonic, sleep

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path[:0] = [str(HERE), str(ROOT / "BKL046-MARS-DECam-R4-Firmato-Differenziale-20261209"),
               str(ROOT / "BKL046-MARS-DECam-Profilo-Nativo-Differenziale-20261209"),
               str(ROOT / "BKL046-MARS-DECam-Firmatario-V3-20261209"),
               str(ROOT / "BKL046-MARS-DECam-Avvio-Profilo-R4-20261209"),
               str(ROOT / "BKL046-MARS-DECam-Scadenze-Native-20261209"),
               str(ROOT / "BKL046-MARS-DECam-Lettura-FD3-Operativa-20261210"),
               str(ROOT / "BKL046-MARS-DECam-Padre-Terminale-Differenziale-20261209"),
               str(ROOT / "BKL046-MARS-DECam-Terminale-Differenziale-20261209"),
               str(ROOT / "BKL046-MARS-DECam-Pubblicazione-Differenziale-20261209"),
               str(ROOT / "BKL046-MARS-DECam-Trasporto-Differenziale-20261209")]
from barriera import bind_original
from evidenza import replica
from osserva import _observe_existing
sys.path.insert(0, str(ROOT / "BKL046-MARS-DECam-Canale-Differenziale-20261209"))
from autorita_padre import ParentAuthority

from avvio import DifferentialNativeStart, FRAGMENT_SHA
from profilo import ProfileCustody
from chiusura import DifferentialClose
from finestra import wait_window_gone, window_call
from terminale import digest
from trasporto import ARMS
from render import DESCRIPTOR_SHA, K_ARCHIVE, PLAN_SHA, expected_material, pinned, render


WITNESS = """
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
import threading
import traceback
from PySide6.QtCore import QTimer,Qt
from PySide6.QtWidgets import QApplication,QPlainTextEdit
app=QApplication([])
window=QPlainTextEdit('DECam Orion signed-close witness')
window.setWindowTitle('DSG DECam testimone firmato')
window.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
window.resize(430,210)
window.show()
digests = {}
for leaf in ('decam-orion-startup.js','decam-fragment.xspd','launch-binding.json'):
    path = Path(leaf)
    digests[leaf] = sha256(path.read_bytes()).hexdigest()
    try:
        with path.open('r+b'):
            pass
    except PermissionError:
        continue
    raise AssertionError('The file could be opened in write mode')
with (Path(os.environ['TEMP']) / 'witness.json').open('x') as out:
    json.dump(dict(pid=os.getpid(),digests=digests,hwnd=int(window.winId())),out)
def pipe_worker():
    try:
        exec(compile(sys.argv[3],'<Qt scientific wire witness>','exec'),{})
        Path('wire-finished').touch()
    except Exception:
        traceback.print_exc()
        Path('wire-error').touch()
worker=threading.Thread(target=pipe_worker,daemon=True)
worker.start()
QTimer.singleShot(180000,lambda:app.exit(41))
raise SystemExit(app.exec())
"""


class WitnessOwner:
    def __init__(self, expected, endpoint, worker):
        self.expected = expected
        self.endpoint = endpoint
        self.worker = worker
        self.process = None

    def launch(self, argv, *, cwd, env, stdout, stderr):
        assert list(argv) == self.expected["argv"]
        assert str(cwd) == self.expected["cwd"]
        assert {k: env[k] for k in ("TEMP", "TMP")} == self.expected["tempEnvironment"]
        runtime = "C:/Program Files/DSG-MARS-UI-v11/qt-runtime"
        qt = "import sys; sys.path.insert(0,sys.argv[1]);\n"
        self.process = subprocess.Popen([sys.executable, "-I", "-B", "-S", "-u", "-c", qt+WITNESS,
                                         runtime,self.endpoint,self.worker],
                                        cwd=cwd, env=env, stdin=subprocess.PIPE,bufsize=0,
                                        stdout=stdout, stderr=stderr,creationflags=subprocess.CREATE_NO_WINDOW)


def main(scope, profile, package, mode, evidence, observe, state):
    package = Path(package)
    pinned(package / "tools/scientific_transients/native_read_locks.py",
           "e87c2880ef4f089da9da8709c23080fc7a495746be3f429840193c6dfc393bca")
    sys.path.insert(0, str(package))
    from tools.scientific_transients.native_read_locks import NativeReadLocks
    from scienza import BUDGET_SHA, LocalPipe, ScientificWitness, WORKER, qt_fixture
    from render import canon

    channel = ParentAuthority(sys.stdin.buffer, sys.stdout.buffer, scope)
    plan_file = ROOT / "BKL046-MARS-DECam-Piano-Differenziale-20261209/piano.json"
    library_file = ROOT / "BKL046-MARS-DECam-Profilo-Nativo-Differenziale-20261209/finali/libreria.js"
    review_file = ROOT / "BKL046-MARS-DECam-Fascicolo-Differenziale-20261209/finali/soggetto.json"
    reference = Path("O:/BKL046-MARS-DECam-descrittore-Gaia-v3/descrittore-candidato-Gaia-v3.json")
    plan = json.loads(pinned(plan_file, PLAN_SHA))
    descriptor = json.loads(pinned(reference, DESCRIPTOR_SHA))
    assets = K_ARCHIVE / "BKL046-MARS-DECam-Custodia-FITS-20261209"
    archive = Path("U:/coordinatore-r4-bkl046")
    mars = archive / "MARS-DR2-download" / plan["mars"]["leaf"]
    gaia = archive / "Gaia-DR3-SP-PixInsight-small-1.0.0"
    held = expected_material(plan, descriptor, assets, mars, gaia)
    render_scope = {key: scope[key] for key in ("operation", "reservation", "session", "request")}
    authority = observe()["renderer"]
    profile_root = ROOT / "BKL046-MARS-DECam-profilo-Gaia-XSPD-20261203"
    contract = ROOT / "BKL046-MARS-DECam-Custodia-Profilo-Differenziale-20261209/contratto-profilo.json"
    prefs = ProfileCustody(contract, ordinary=Path(os.environ["APPDATA"])/"Pleiades", open_locks=NativeReadLocks,
                           observe=lambda: observe()["renderer"] == authority)
    ui_path = ROOT/"BKL046-MARS-DECam-chiusura-custodita-20261203/testimone.py"
    ui = {"__file__":str(ui_path)}
    exec(compile(pinned(ui_path, "7d8e6a644a8814165bd644cc59ce21e565b26ed5ce3f5f23b5d7c9432fd49039"),
                 str(ui_path),"exec"),ui)
    scratch = K_ARCHIVE / "decam-scratch" / scope["reservation"]
    scratch.parent.mkdir(exist_ok=True)
    with TemporaryDirectory(prefix="window-", dir=Path(evidence).parent) as root, ExitStack() as stack:
        directory = Path(root) / scope["reservation"]
        directory.mkdir()
        scratch.mkdir()
        owner = None
        released = False
        started = False
        prefs_held = False
        scientific = closer = None
        closed = False
        endpoint = r"\\.\pipe\BKL046-MARS-PIPE-" + scope["nonce"]
        listener = stack.enter_context(LocalPipe(endpoint))
        try:
            prefs.acquire()
            prefs_held = True
            nonce = scope["nonce"]
            invocations = {arm:"witness-"+arm for arm in ARMS}
            result = render(plan_file=plan_file, library_file=library_file, review_file=review_file,
                            previous_descriptor=reference, scope=render_scope, authority=authority, nonce=nonce,
                            invocations=invocations,
                            directory=directory, scratch=scratch, assets=assets, mars=mars, gaia=gaia,
                            held_material=held, settings_file=profile_root/"settings-candidata.json",
                            fragment_file=profile_root/"decam-fragment.xspd")
            result = prefs.bind(result)
            result["launcher"]["timeBudgetSha256"]=BUDGET_SHA
            result["mandateTarget"]["bindingSha256"]=digest(canon(result["launcher"]))
            target = result["mandateTarget"]
            owner = WitnessOwner(result["launcher"],endpoint,WORKER)
            launcher = DifferentialNativeStart(owner, check_image=lambda p, h: bool(pinned(p, h)),
                                               open_locks=NativeReadLocks, scan_pixinsight=lambda: ())
            assert channel.verify_reviewed_trial(PLAN_SHA, profile) is True
            listener.begin_accept()
            assert launcher.start(scope=scope, material=result, issue_start=channel.issue_start,
                                  consume_start=channel.consume_start, assert_running=channel.assert_running,
                                  observe=lambda: observe()["renderer"], check_custody=lambda observed: observed == held,
                                  check_profile=prefs.check,
                                  check_storage=lambda cwd, temp: cwd == directory and temp == scratch and temp.is_dir()
                                  ) == target
            started = True
            deadline=monotonic()+7
            while not (scratch/"witness.json").is_file() and owner.process.poll() is None and monotonic()<deadline:
                sleep(.025)
            observed = json.loads((scratch / "witness.json").read_bytes())
            assert observed["digests"] == {"decam-orion-startup.js":target["entrySha256"],
                                            "decam-fragment.xspd":FRAGMENT_SHA,
                                            "launch-binding.json":target["bindingSha256"]}
            assert observed["pid"]==owner.process.pid
            image = digest(Path(sys.executable).read_bytes())
            handle = int(owner.process._handle)
            def identity():
                return ui["inspect_handle"](owner.process,handle,image)
            def live():
                return owner.process.poll() is None and observe()["renderer"]==authority
            def wait_exit():
                owner.process.wait(timeout=8)
                return identity()
            terminal_scope=dict(render_scope,nonce=nonce,descriptorSha256=PLAN_SHA)
            next_check = 0.0
            def sample():
                nonlocal next_check
                if owner.process.poll() is not None:
                    return False
                now=monotonic()
                if now>=next_check:
                    if not live():
                        return False
                    next_check=now+.10
                return True
            connection=listener.accept(5)
            original=stack.enter_context(qt_fixture.identity(owner.process.pid))
            work=ScientificWitness(directory=directory,plan_file=plan_file,plan=plan,archive=assets,
                                   scope=terminal_scope,invocations=invocations,
                                   binding_sha256=target["bindingSha256"],live=sample)
            try:
                receipt=work.run(connection,original,owner.process,profile_root)
            finally:
                scientific=getattr(work,"parent",None)
            owner.process.stdin.close()
            deadline=monotonic()+7
            while not (directory/"wire-finished").is_file() and owner.process.poll() is None and monotonic()<deadline:
                sleep(.025)
            assert (directory/"wire-finished").is_file() and not (directory/"wire-error").exists()
            def guarded_window(ticket, path, *, close):
                nonlocal closed
                result=window_call(ticket,path,close=close)
                if close:
                    closed=result["closePosted"]
                return result
            closer=DifferentialClose(window_call=guarded_window,wait_window_gone=wait_window_gone,open_locks=NativeReadLocks)
            current=identity()
            window_target = dict(operation=scope["operation"],reservation=scope["reservation"],request=nonce,
                      scientificRequest=scope["request"],descriptorSha256=PLAN_SHA,claimSha256=target["bindingSha256"],
                      pid=owner.process.pid,hwnd=observed["hwnd"],session=scope["session"],
                      title="DSG DECam testimone firmato",creationFiletime=current["creationFiletime"],
                      imageSha256=image,registry=str(state),acquiredSha256=authority["activeSha256"],
                      originalSha256=authority["originalSha256"],callerPid=authority["callerPid"],
                      parentPid=authority["parentPid"],parentCreationFiletime=authority["parentFiletime"])
            proof=closer.run(terminal=scientific,directory=directory,target=window_target,observe_original=identity,
                authorize=channel.issue_close,consume=channel.consume_close,check_custody=live,wait_original_exit=wait_exit,
                verify_after_exit=lambda:owner.process.poll()==0 and observe()["renderer"]==authority)
            assert proof["terminalSha256"]==receipt["receiptSha256"]
            if mode=="wrongExit":
                proof["creationFiletime"]=str(int(proof["creationFiletime"])+1)
            assert channel.finish(proof) is True
            scientific.release_original(lambda _:owner.process.poll()==0)
            scientific=None
            launcher.release_original(lambda item: item.process.poll() == 0)
            released = True
            assert mode == "valid"
            acknowledgements=(directory/"native-stdout.log").read_bytes().splitlines()
            assert acknowledgements==[b"ACK_OK"]*11
            answer = dict(exitCode=0,writeDenied=True,fragmentWriteDenied=True,ordinarySettingsHeld=True,
                          wireAcknowledgements=len(acknowledgements),actualStageReceipts=len(receipt["observed"]["stages"]),
                          observedDelaysSeconds=work.delayed,
                          terminalReceipt=receipt["observed"],
                          witnessPid=owner.process.pid,closePosted=closed,terminalSha256=proof["terminalSha256"],
                          frameSha256=proof["frameSha256"])
        except ValueError as exc:
            errors = dict(wrongFrame="MARS_AUTH_ACTION_PACKET_SCOPE",wrongExit="MARS_AUTH_RELEASE_EXIT",
                          replayedObservation="DECAM_CHANNEL_FAILED")
            assert str(exc) == errors.get(mode) and owner.process is not None, exc
            assert closed==(mode=="wrongExit")
            answer = dict(refusal=str(exc), closePosted=closed)
        finally:
            if owner is not None and owner.process is not None:
                if owner.process.poll() is None:
                    owner.process.kill()
                    owner.process.wait(timeout=10)
                if closer is not None and closer._locks is not None:
                    closer.release_after_exit(lambda:owner.process.poll() is not None)
                if scientific is not None:
                    scientific.release_original(lambda _:owner.process.poll() is not None)
                if started and not released:
                    launcher.release_original(lambda item: item.process.poll() is not None)
            if prefs_held:
                prefs.release(lambda: owner is None or owner.process is None or owner.process.poll() is not None)
            (scratch / "witness.json").unlink(missing_ok=True)
            scratch.rmdir()
    with Path(evidence).open("x", encoding="ascii") as output:
        json.dump(answer, output)


if __name__ == "__main__":
    subject, package, mode, evidence, registry = sys.argv[1:]
    state = replica(registry)
    continuation = bind_original(subject)
    scope = {**continuation["scope"], "nonce":continuation["nonce"]}
    assert scope["originalParentPid"] == os.getpid()
    binding = {key:continuation[key] for key in ("scope", "ack", "grant", "guardian_pid")}
    with _observe_existing(state, **binding) as observe:
        main(scope, continuation["reviewed_ui"], package, mode, evidence, observe, state)
    if mode != "valid":
        raise SystemExit(41)
