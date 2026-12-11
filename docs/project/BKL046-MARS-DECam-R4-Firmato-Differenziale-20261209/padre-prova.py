"""Exercise the signed channel with the differential launcher and a real witness."""

import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from uuid import uuid4

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
from evidenza import replica
from osserva import _observe_existing
sys.path.insert(0, str(ROOT / "BKL046-MARS-DECam-Canale-Differenziale-20261209"))
from autorita_padre import ParentAuthority

sys.path.insert(0, str(ROOT / "BKL046-MARS-DECam-Avvio-Differenziale-20261209"))
from collaudo import WitnessOwner
from avvio import DifferentialNativeStart
from render import DESCRIPTOR_SHA, K_ARCHIVE, PLAN_SHA, expected_material, pinned, render


def main(scope, profile, package, mode, evidence, observe):
    package = Path(package)
    pinned(package / "tools/scientific_transients/native_read_locks.py",
           "e87c2880ef4f089da9da8709c23080fc7a495746be3f429840193c6dfc393bca")
    sys.path.insert(0, str(package))
    from tools.scientific_transients.native_read_locks import NativeReadLocks

    channel = ParentAuthority(sys.stdin.buffer, sys.stdout.buffer, scope)
    plan_file = ROOT / "BKL046-MARS-DECam-Piano-Differenziale-20261209/piano.json"
    library_file = ROOT / "BKL046-MARS-DECam-Ingresso-Nativo-Differenziale-20261209/finali/libreria.js"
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
    scratch = K_ARCHIVE / "decam-scratch" / scope["reservation"]
    scratch.parent.mkdir(exist_ok=True)
    with TemporaryDirectory(prefix="decam-signed-witness-", dir="O:/") as root:
        directory = Path(root) / scope["reservation"]
        directory.mkdir()
        scratch.mkdir()
        owner = None
        released = False
        started = False
        try:
            result = render(plan_file=plan_file, library_file=library_file, review_file=review_file,
                            previous_descriptor=reference, scope=render_scope, authority=authority, nonce=uuid4().hex,
                            invocations={arm: "witness-" + arm for arm in plan["armOrder"]},
                            directory=directory, scratch=scratch, assets=assets, mars=mars, gaia=gaia,
                            held_material=held, profile={
                                "catalogSha256": "4"*64, "configuredGaiaSha256": plan["configuredGaiaSha256"],
                                "filterExports": {"baselineCatalogSha256": "5"*64,
                                                  "readbackCatalogSha256": "4"*64}})
            target = result["mandateTarget"]
            owner = WitnessOwner(result["launcher"])
            launcher = DifferentialNativeStart(owner, check_image=lambda p, h: bool(pinned(p, h)),
                                               open_locks=NativeReadLocks, scan_pixinsight=lambda: ())
            assert channel.verify_reviewed_trial(PLAN_SHA, profile) is True
            permit = channel.issue_start(target)
            assert launcher.start(scope=scope, material=result, permit=permit,
                                  consume_start=channel.consume_start, assert_running=channel.assert_running,
                                  observe=lambda: observe()["renderer"], check_custody=lambda observed: observed == held,
                                  check_profile=lambda payload: payload == result["payload"],
                                  check_storage=lambda cwd, temp: cwd == directory and temp == scratch and temp.is_dir()
                                  ) == target
            started = True
            owner.process.communicate("exit\n", timeout=15)
            observed = json.loads((scratch / "witness.json").read_bytes())
            assert observed == dict(entrySha256=target["entrySha256"], writeDenied=13,
                                    pid=owner.process.pid, cwd=str(directory))
            launcher.release_original(lambda item: item.process.poll() == 37)
            released = True
            assert mode == "valid"
            try:
                channel.consume_start(permit, target)
            except ValueError as exc:
                assert str(exc) == "DECAM_CHANNEL_ORDER_OR_SCOPE"
            else:
                raise AssertionError("The controller accepted a replay")
            answer = dict(exitCode=37, writeDenied=True, replayRefused=True, witnessPid=owner.process.pid,
                          entrySha256=target["entrySha256"], bindingSha256=target["bindingSha256"])
        except ValueError as exc:
            errors = dict(altered="MARS_AUTH_ACTION_PACKET_SCOPE", drift="DECAM_CHANNEL_PARENT_DRIFT",
                          original="DECAM_CHANNEL_PARENT_DRIFT")
            assert str(exc) == errors.get(mode) and (owner is None or owner.process is None), exc
            answer = dict(refusal=str(exc), witnessStarted=False)
        finally:
            if owner is not None and owner.process is not None:
                if owner.process.poll() is None:
                    owner.process.kill()
                    owner.process.wait(timeout=10)
                if started and not released:
                    launcher.release_original(lambda item: item.process.poll() is not None)
            (scratch / "witness.json").unlink(missing_ok=True)
            scratch.rmdir()
    with Path(evidence).open("x", encoding="ascii") as output:
        json.dump(answer, output)


if __name__ == "__main__":
    scope, profile, package, mode, evidence, binding = json.loads(sys.stdin.buffer.readline())
    state = replica(binding.pop("state"))
    assert scope["originalParentPid"] == os.getpid()
    with _observe_existing(state, **binding) as observe:
        main(scope, profile, package, mode, evidence, observe)
