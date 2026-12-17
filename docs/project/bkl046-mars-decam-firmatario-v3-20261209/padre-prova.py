"""Exercise the signed channel with the differential launcher and a real witness."""

import json
import os
from pathlib import Path
import subprocess
import sys
from hashlib import sha256

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path[:0] = [str(HERE), str(ROOT / "BKL046-MARS-DECam-R4-Firmato-Differenziale-20261209"),
               str(ROOT / "BKL046-MARS-DECam-Profilo-Nativo-Differenziale-20261209"),
               str(ROOT / "BKL046-MARS-DECam-Avvio-Profilo-R4-20261209")]
from evidenza import replica
from osserva import _observe_existing
sys.path.insert(0, str(ROOT / "BKL046-MARS-DECam-Canale-Differenziale-20261209"))
from autorita_padre import ParentAuthority

from avvio import DifferentialNativeStart, FRAGMENT_SHA
from profilo import ProfileCustody
from render import DESCRIPTOR_SHA, K_ARCHIVE, PLAN_SHA, canon, expected_material, pinned, render


WITNESS = """
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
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
    json.dump(dict(pid=os.getpid(),digests=digests),out)
assert sys.stdin.readline().strip() == 'exit'
raise SystemExit(37)
"""


class WitnessOwner:
    def __init__(self, expected):
        self.expected = expected
        self.process = None

    def launch(self, argv, *, cwd, env, stdout, stderr):
        assert list(argv) == self.expected["argv"]
        assert str(cwd) == self.expected["cwd"]
        assert {k: env[k] for k in ("TEMP", "TMP")} == self.expected["tempEnvironment"]
        self.process = subprocess.Popen([sys.executable, "-I", "-B", "-S", "-c", WITNESS],
                                        cwd=cwd, env=env, stdin=subprocess.PIPE, text=True,
                                        stdout=stdout, stderr=stderr)


def main(scope, profile, package, mode, evidence, observe, nonce, budget):
    package = Path(package)
    pinned(package / "tools/scientific_transients/native_read_locks.py",
           "e87c2880ef4f089da9da8709c23080fc7a495746be3f429840193c6dfc393bca")
    sys.path.insert(0, str(package))
    from tools.scientific_transients.native_read_locks import NativeReadLocks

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
    scratch = K_ARCHIVE / "decam-scratch" / scope["reservation"]
    scratch.parent.mkdir(exist_ok=True)
    directory = Path(evidence).parent / scope["reservation"]
    directory.mkdir()
    scratch.mkdir()
    owner = None
    released = False
    started = False
    prefs_held = False
    try:
        prefs.acquire()
        prefs_held = True
        result = render(plan_file=plan_file, library_file=library_file, review_file=review_file,
                        previous_descriptor=reference, scope=render_scope, authority=authority, nonce=nonce,
                        invocations={arm: "witness-" + arm for arm in plan["armOrder"]},
                        directory=directory, scratch=scratch, assets=assets, mars=mars, gaia=gaia,
                        held_material=held, settings_file=profile_root/"settings-candidata.json",
                        fragment_file=profile_root/"decam-fragment.xspd")
        result = prefs.bind(result)
        result["launcher"]["timeBudgetSha256"] = budget
        result["mandateTarget"]["bindingSha256"] = sha256(canon(result["launcher"])).hexdigest()
        target = result["mandateTarget"]
        owner = WitnessOwner(result["launcher"])
        launcher = DifferentialNativeStart(owner, check_image=lambda p, h: bool(pinned(p, h)),
                                           open_locks=NativeReadLocks, scan_pixinsight=lambda: ())
        assert channel.verify_reviewed_trial(PLAN_SHA, profile) is True
        permit = None

        def issue(candidate):
            nonlocal permit
            permit = channel.issue_start(candidate)
            return permit
        if mode == "fragment":
            result["fragment"] += b"\n"
        if mode == "contract":
            result["launcher"]["profileContractSha256"] = "0"*64
        assert launcher.start(scope=scope, material=result, issue_start=issue,
                              consume_start=channel.consume_start, assert_running=channel.assert_running,
                              observe=lambda: observe()["renderer"], check_custody=lambda observed: observed == held,
                              check_profile=prefs.check,
                              check_storage=lambda cwd, temp: cwd == directory and temp == scratch and temp.is_dir()
                              ) == target
        started = True
        owner.process.communicate("exit\n", timeout=15)
        observed = json.loads((scratch / "witness.json").read_bytes())
        assert observed == dict(digests={"decam-orion-startup.js":target["entrySha256"],
                                        "decam-fragment.xspd":FRAGMENT_SHA,
                                        "launch-binding.json":target["bindingSha256"]},pid=owner.process.pid)
        launcher.release_original(lambda item: item.process.poll() == 37)
        released = True
        assert mode == "valid"
        try:
            channel.consume_start(permit, target)
        except ValueError as exc:
            assert str(exc) == "DECAM_CHANNEL_ORDER_OR_SCOPE"
        else:
            raise AssertionError("The controller accepted a replay")
        answer = dict(exitCode=37, writeDenied=True, fragmentWriteDenied=True,
                      ordinarySettingsHeld=True, replayRefused=True, witnessPid=owner.process.pid,
                      entrySha256=target["entrySha256"], bindingSha256=target["bindingSha256"])
    except ValueError as exc:
        errors = dict(altered="MARS_AUTH_ACTION_PACKET_SCOPE", fragment="DECAM_START_PROFILE_FRAGMENT",
                      contract="DECAM_START_PROFILE_CONTRACT")
        assert str(exc) == errors.get(mode) and (owner is None or owner.process is None), exc
        answer = dict(refusal=str(exc), witnessStarted=False)
    finally:
        if owner is not None and owner.process is not None:
            if owner.process.poll() is None:
                owner.process.kill()
                owner.process.wait(timeout=10)
            if started and not released:
                launcher.release_original(lambda item: item.process.poll() is not None)
        if prefs_held:
            prefs.release(lambda: owner is None or owner.process is None or owner.process.poll() is not None)
        (scratch / "witness.json").unlink(missing_ok=True)
        scratch.rmdir()
    with Path(evidence).open("x", encoding="ascii") as output:
        json.dump(answer, output)


if __name__ == "__main__":
    scope, profile, package, mode, evidence, binding, nonce, budget = json.loads(sys.stdin.buffer.readline())
    state = replica(binding.pop("state"))
    assert scope["originalParentPid"] == os.getpid()
    with _observe_existing(state, **binding) as observe:
        main(scope, profile, package, mode, evidence, observe, nonce, budget)
