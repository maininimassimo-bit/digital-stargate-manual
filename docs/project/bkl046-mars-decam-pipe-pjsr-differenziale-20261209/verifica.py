"""Replay JavaScript channel messages through a real Qt client and the Python parent."""

from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
from hashlib import sha256
import json
from pathlib import Path
import runpy
import subprocess
import sys
from tempfile import TemporaryDirectory
from uuid import uuid4


ROOT = Path(__file__).resolve().parent
DEPENDENCIES = {
    "BKL046-MARS-DECam-Trasporto-Differenziale-20261209/trasporto.py":
        "a51ab7aeedf302441287a4fbee2b74aeaebd8c824fd70d2de6193bb46ac825af",
    "BKL046-MARS-DECam-Trasporto-Differenziale-20261209/collaudo.py":
        "4f3a327547236e80b5b5aa5d244a7363386d142ca4d3e140ef743b12cf8a3a93",
    "BKL046-MARS-DECam-Pubblicazione-Differenziale-20261209/pubblica.py":
        "82a90b602542db1a700f312baa8ee38c0abb75c8915b297c194f2a5d1f8b0199",
    "BKL046-MARS-DECam-Pubblicazione-Differenziale-20261209/collaudo.py":
        "eaf33816319a3990374e3c75cc63adf4f07a93aaf2dd8928c3da15d80e0292e3",
    "BKL046-MARS-DECam-Produttore-Differenziale-20261209/collaudo.cjs":
        "e6056cef4b2476bf99b54f7f04e4f5e4e5bce111e4acdf9d3eee03feb0b56254",
    "BKL046-MARS-DECam-Produttore-Differenziale-20261209/produttore.js":
        "57fd0a1f23d326f3a91b22b6be7c65781a5807f0d5c29325d7e611960ed54e5d",
}


def main(output):
    files = [ROOT.parent / name for name in DEPENDENCIES]
    for file, pin in zip(files, DEPENDENCIES.values(), strict=True):
        if sha256(file.read_bytes()).hexdigest() != pin:
            raise ValueError(f"Fixed dependency differs: {file.name}")
    sys.path[:0] = [str(file.parent) for file in files]
    from server import ScientificPipe
    from trasporto import ARMS, kernel_client_pid
    test = runpy.run_path(str(files[1]))
    publication = runpy.run_path(str(files[3]))
    o = Path("O:/")
    pipe_class = test["load"](o / "BKL046-MARS-DECam-attesta-mailbox-20261203/pipe_locale.py",
                               "5e05286da8fc0c27782b04a3c18153adadbEE86e0f273ee30dd28a0598e06a2d".lower())["LocalPipe"]
    handle_class = test["load"](o / "BKL046-MARS-roundtrip-padre-figlio-v1/identita.py",
                                 "3ec43f484c239bdf6d002d1b455fb033baee84c1ba13a2bf324aa92703c15eca")["LiveProcess"]
    address = r"\\.\pipe\BKL046-MARS-PIPE-" + uuid4().hex
    with TemporaryDirectory() as work, ExitStack() as stack:
        directory = Path(work)
        listener = stack.enter_context(pipe_class(address))
        listener.begin_accept()
        child = stack.enter_context(subprocess.Popen(
            [sys.executable, "-I", "-B", "-S", "-u", "-c", publication["QFILE"], test["QT_RUNTIME"], address],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE))
        stack.callback(test["stop_fixture"], child)
        original = stack.enter_context(handle_class(child.pid))
        facts = original.observe()
        wire = listener.accept(4)
        assert kernel_client_pid(wire) == child.pid
        js = json.loads(subprocess.check_output([publication["NODE"], str(ROOT / "collaudo.cjs"),
                                                 str(facts["session"])], timeout=15))
        cases = {stage["arm"]: stage for stage in js["stages"]}
        proofs = {arm: cases[arm]["proof"] for arm in ARMS}
        held = []

        def verify_spfc(slot, length, pin):
            arm = slot["arm"]
            proof = proofs[arm]
            assert length == 123*(ARMS.index(arm)+1) and pin == proof["xisfSha256"]
            held.append(arm)
            return proof

        def final(slot, reply):
            arm = slot["arm"]
            assert arm == held[-1] and reply["evidence"]["formatReadback"]["arm"] == arm
            return True

        parent = ScientificPipe(wire, original, scope=js["run"], launch_facts=facts,
                  invocations={arm: "fixture-" + arm for arm in ARMS},
                  input_pins={arm: proofs[arm]["inputFitsSha256"] for arm in ARMS},
                  directory=directory, assert_directory=lambda actual: actual == directory,
                  assert_admitted=lambda binding: binding == js["run"], hold_spfc=verify_spfc, verify_artifacts=final)

        def transmit():
            try:
                for event in js["events"]:
                    child.stdin.write(json.dumps(event).encode("ascii") + b"\n")
                    child.stdin.flush()
            finally:
                child.stdin.close()

        with ThreadPoolExecutor(max_workers=1) as pool:
            send = pool.submit(transmit)
            for arm in ARMS:
                test["reject"](lambda: parent.receive_stage(arm, request_sha256=cases[arm]["requestSha256"]),
                               "DECAM_DIFFERENTIAL_SPFC_REQUIRED")
                assert parent.receive_spfc(arm) == proofs[arm]
                result = parent.receive_stage(arm, request_sha256=cases[arm]["requestSha256"])
                assert result["arm"] == arm and result["modelReviewed"]
            send.result(timeout=5)
        assert child.wait(timeout=5) == 0, child.stderr.read().decode(errors="replace")
        count = child.stdout.read().splitlines()
        assert count == [b"ACK_OK"]*8 and held == list(ARMS)
    with output.open("x", encoding="utf-8", newline="\n") as out:
        json.dump({"stagesThroughOriginalQtPipe": 3, "wireAcknowledgements": len(count),
                   "javascriptNegativeCases": js["negativeCases"], "nativeExecutions": 0,
                   "admissionSimulated": True, "artifactCustodySimulated": True},
                  out, sort_keys=True, indent=2, allow_nan=False)
        out.write("\n")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
