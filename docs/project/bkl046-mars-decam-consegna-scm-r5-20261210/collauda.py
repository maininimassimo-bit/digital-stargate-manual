from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import runpy
from tempfile import TemporaryDirectory
from threading import Barrier


HERE = Path(__file__).parent
SHIP = runpy.run_path(str(HERE/"consegna-protetta.py"))
PACKAGE = HERE.parent/"BKL046-MARS-DECam-Pacchetto-SCM-V4-R5-20261210"
CONTROL = runpy.run_path(str(PACKAGE/"controllo.py"))
ACCESS = runpy.run_path(str(PACKAGE/"accesso.py"))
JOB = b'{"job":"simulato"}'
HANDOFF = b'{"handoff":"simulato"}'


def refusal(label, call):
    try:
        call()
    except ValueError as error:
        assert str(error) == label, str(error)
    else:
        raise AssertionError(label)


def run():
    with TemporaryDirectory(prefix="decam-scm-delivery-") as work:
        parent = Path(work).resolve()
        target, failed, changed, race = (parent/name for name in ("once", "failed", "changed", "race"))
        for directory in (target, failed, changed, race):
            directory.mkdir()

        with SHIP["retained"](target) as (handle, fence):
            refusal("DECAM_SCM_DELIVERY_DACL_INHERITANCE", lambda: SHIP["check_acl"](ACCESS, handle))

            def verifier(path):
                assert path.parent != target/"requests"
                assert not (target/"requests").exists()
                assert path.read_bytes() == JOB
                return "accepted"

            assert SHIP["publish"](target, HANDOFF, JOB, fence=fence, verify=verifier,
                                   check_record=CONTROL["stable"]) == "accepted"
            assert (target/"requests"/"handoff.json").read_bytes() == HANDOFF
            refusal("DECAM_SCM_DELIVERY_EXISTS", lambda: SHIP["publish"](
                target, HANDOFF, JOB, fence=fence, verify=verifier, check_record=CONTROL["stable"]))

        def reject(path):
            raise ValueError("MOCK_AUTHENTICATION_FAILED")

        def modify(path):
            path.write_bytes(b"x"+JOB[1:])
            return True

        for candidate, verifier, reason in ((failed, reject, "MOCK_AUTHENTICATION_FAILED"),
                                             (changed, modify, "DECAM_SCM_DELIVERY_INPUT_DRIFT")):
            with SHIP["retained"](candidate) as (_, fence):
                refusal(reason, lambda: SHIP["publish"](
                    candidate, HANDOFF, JOB, fence=fence, verify=verifier, check_record=CONTROL["stable"]))
                assert not tuple(candidate.iterdir())

        barrier = Barrier(2, timeout=10)
        def concurrent(data):
            def ready(path):
                barrier.wait()
                return path.read_bytes()
            with SHIP["retained"](race) as (_, fence):
                try:
                    return SHIP["publish"](race, HANDOFF, data, fence=fence, verify=ready,
                                            check_record=CONTROL["stable"])
                except OSError as error:
                    assert getattr(error, "winerror", None) in (5, 80, 183)
                    return None
        with ThreadPoolExecutor(max_workers=2) as pool:
            outcomes = list(pool.map(concurrent, (JOB, b'{"job":"secondo"}')))
        accepted, = (value for value in outcomes if value is not None)
        assert tuple(leaf.name for leaf in race.iterdir()) == ("requests",)
        assert (race/"requests"/"job.json").read_bytes() == accepted
        assert (race/"requests"/"handoff.json").read_bytes() == HANDOFF
        refusal("DECAM_SCM_DELIVERY_ADMIN_CONTEXT", lambda: SHIP["protected_deliver"](
            parent/"job", parent/"handoff", parent/"gh"))
        print(json.dumps({"actualWindowsDirectoryRename": True, "bothFilesAppearedTogether": True,
                          "existingRequestRefused": True, "preflightRefusalPublishedNothing": True,
                          "changedStagingRefused": True, "concurrentWritersOneWinner": True,
                          "unprotectedDirectoryRefused": True, "ordinaryTokenRefused": True,
                          "actualR4LeaseUsed": False, "simulatedPreflight": True,
                          "installedFilesChanged": False, "serviceStarted": False}, indent=2))


if __name__ == "__main__":
    run()
