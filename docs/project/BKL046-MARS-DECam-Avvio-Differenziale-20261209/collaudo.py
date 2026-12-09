"""Use the real renderer and Windows locks with an independent Python process."""

from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import time_ns
from uuid import uuid4


ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "BKL046-MARS-DECam-Render-Avvio-Differenziale-20261209"))
from render import DESCRIPTOR_SHA, K_ARCHIVE, OPERATION, PLAN_SHA, expected_material, pinned, render
from avvio import DifferentialNativeStart


WITNESS = """
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
path = Path('decam-orion-startup.js')
with path.open('rb') as file:
    digest = sha256(file.read()).hexdigest()
try:
    fd = os.open(path, os.O_WRONLY)
except OSError as exc:
    error = exc.winerror or exc.errno
else:
    os.close(fd)
    raise AssertionError('The startup could be opened for writes')
temp = Path(os.environ['TEMP'])
assert str(temp) == os.environ['TMP']
with (temp / 'witness.json').open('x') as out:
    json.dump(dict(entrySha256=digest, writeDenied=error, pid=os.getpid(), cwd=os.getcwd()), out)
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


def rejected(callback, expected):
    try:
        callback()
    except ValueError as exc:
        if str(exc) != expected:
            raise
    else:
        raise AssertionError(f"Expected refusal: {expected}")


def main(output, package):
    custody_source = package / "tools/scientific_transients/native_read_locks.py"
    pinned(custody_source, "e87c2880ef4f089da9da8709c23080fc7a495746be3f429840193c6dfc393bca")
    sys.path.insert(0, str(package))
    from tools.scientific_transients.native_read_locks import NativeReadLocks
    plan_file = ROOT / "BKL046-MARS-DECam-Piano-Differenziale-20261209/piano.json"
    library_file = ROOT / "BKL046-MARS-DECam-Ingresso-Nativo-Differenziale-20261209/finali/libreria.js"
    review_file = ROOT / "BKL046-MARS-DECam-Fascicolo-Differenziale-20261209/finali/soggetto.json"
    reference = Path("O:/BKL046-MARS-DECam-descrittore-Gaia-v3/descrittore-candidato-Gaia-v3.json")
    plan = json.loads(pinned(plan_file, PLAN_SHA))
    descriptor = json.loads(pinned(reference, DESCRIPTOR_SHA))
    assets = K_ARCHIVE / "BKL046-MARS-DECam-Custodia-FITS-20261209"
    h = Path("U:/coordinatore-r4-bkl046")
    mars = h / "MARS-DR2-download" / plan["mars"]["leaf"]
    gaia = h / "Gaia-DR3-SP-PixInsight-small-1.0.0"
    material = expected_material(plan, descriptor, assets, mars, gaia)
    scratch_root = K_ARCHIVE / "decam-scratch"
    scratch_root.mkdir(exist_ok=True)
    negatives = {
        "target": "DECAM_START_TARGET", "expired": "DECAM_START_LAST_FENCE",
        "parent": "DECAM_START_ORIGINAL_PARENT", "profile": "DECAM_START_LIVE_CUSTODY",
        "consume": "DECAM_START_CONSUMPTION", "postConsume": "DECAM_START_RUNNING_GATE",
        "request": "DECAM_START_ENTRY_SCOPE",
    }

    def run(case):
        reservation = str(uuid4())
        with TemporaryDirectory(prefix="decam-witness-", dir="O:/") as work:
            directory = (Path(work) / reservation)
            directory.mkdir()
            scratch = scratch_root / reservation
            scratch.mkdir()
            try:
                scope = dict(operation=OPERATION, reservation=reservation, session=2, request="witness-request")
                authority = {key: scope[key] for key in ("operation", "reservation", "session")} | {
                    "currentSha256": "1"*64, "activeSha256": "2"*64, "originalSha256": "3"*64,
                    "guardianPid": 111, "parentPid": os.getpid(), "callerPid": 333,
                    "parentFiletime": "134401234567890001", "descriptorSha256": PLAN_SHA,
                }
                result = render(plan_file=plan_file, library_file=library_file, review_file=review_file,
                                previous_descriptor=reference, scope=scope, authority=authority, nonce=uuid4().hex,
                                invocations={arm: "witness-" + arm for arm in plan["armOrder"]},
                                directory=directory, scratch=scratch, assets=assets, mars=mars, gaia=gaia,
                                held_material=material, profile={"catalogSha256": "4"*64,
                                    "configuredGaiaSha256": plan["configuredGaiaSha256"],
                                    "filterExports": {"baselineCatalogSha256": "5"*64, "readbackCatalogSha256": "4"*64}})
                expected = result["mandateTarget"]
                changed = deepcopy(result)
                if case == "target":
                    changed["payload"] += b"\n"
                expires = time_ns() // 1_000_000 + (0 if case == "expired" else 45_000)
                permit = dict(expected, expiresMs=expires)
                owner = WitnessOwner(result["launcher"])
                events = []

                def consume(seen, target):
                    assert not events and (seen, target) == (permit, expected)
                    events.append("consumed")
                    return case != "consume"

                def running(observed):
                    assert events == ["consumed"] and observed == reservation and owner.process is None
                    events.append("checked")
                    return case != "postConsume"

                start = DifferentialNativeStart(owner, check_image=lambda p, h: bool(pinned(p, h)),
                                                open_locks=NativeReadLocks, scan_pixinsight=lambda: ())
                args = dict(scope=dict(scope, originalParentPid=0 if case == "parent" else os.getpid()),
                            material=changed, permit=permit, consume_start=consume, assert_running=running,
                            observe=lambda: authority, check_custody=lambda observed: observed == material,
                            check_profile=lambda payload: case != "profile" and payload == result["payload"],
                            check_storage=lambda cwd, temp: cwd == directory and temp == scratch and temp.is_dir())
                if case == "request":
                    args["scope"]["request"] = "different-request"
                if case in negatives:
                    rejected(lambda: start.start(**args), negatives[case])
                    assert owner.process is None
                    startup = directory / "decam-orion-startup.js"
                    if startup.is_file():
                        with startup.open("r+b"):
                            pass
                    return None

                assert start.start(**args) == expected
                assert events == ["consumed", "checked"]
                released = False
                try:
                    rejected(lambda: start.release_original(lambda item: item.process.poll() is not None),
                             "DECAM_START_EXIT_UNPROVEN")
                    rejected(lambda: start.start(**args), "DECAM_START_ALREADY_ATTEMPTED")
                    owner.process.communicate("exit\n", timeout=15)
                    assert owner.process.returncode == 37
                    observed = json.loads((scratch / "witness.json").read_bytes())
                    assert observed == dict(entrySha256=expected["entrySha256"], writeDenied=13,
                                            pid=owner.process.pid, cwd=str(directory))
                    start.release_original(lambda item: item.process.poll() == 37)
                    released = True
                    with (directory / "decam-orion-startup.js").open("r+b"):
                        pass
                    return dict(originalExitCode=37, writeDeniedDuringWitness=True, writeOpenAfterExit=True,
                                tempOnPhysicalK=True, targetSha256=sha256(result["payload"]).hexdigest())
                finally:
                    if owner.process.poll() is None:
                        owner.process.kill()
                        owner.process.wait(timeout=10)
                    if not released:
                        start.release_original(lambda item: item.process.poll() is not None)
            finally:
                (scratch / "witness.json").unlink(missing_ok=True)
                scratch.rmdir()

    success = run("success")
    for case in negatives:
        run(case)
    report = dict(witness=success, refusals=list(negatives), repeatedDispatchRefused=True,
                  syntheticPermit=True, authoritativeR4Admission=False, pixInsightStarted=False)
    with output.open("x", encoding="utf-8") as file:
        json.dump(report, file, indent=2)
        file.write("\n")


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
