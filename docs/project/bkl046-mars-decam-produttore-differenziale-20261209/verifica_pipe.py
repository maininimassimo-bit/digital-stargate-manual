"""Transfer the exact JavaScript frame bytes to the Windows parent fixture."""

from contextlib import ExitStack
from hashlib import sha256
import json
from pathlib import Path
import runpy
import subprocess
import sys
from uuid import uuid4


ROOT = Path(__file__).resolve().parent
TRANSPORT = ROOT.parent / "BKL046-MARS-DECam-Trasporto-Differenziale-20261209"
NODE = r"C:\Program Files\DSG-MARS-v12-Signer\node.exe"
SOURCES = {
    "trasporto.py": "a51ab7aeedf302441287a4fbee2b74aeaebd8c824fd70d2de6193bb46ac825af",
    "collaudo.py": "4f3a327547236e80b5b5aa5d244a7363386d142ca4d3e140ef743b12cf8a3a93",
}


def main(output):
    for name, pin in SOURCES.items():
        if sha256((TRANSPORT / name).read_bytes()).hexdigest() != pin:
            raise ValueError(f"Fixed parent component differs: {name}")
    sys.path.insert(0, str(TRANSPORT))
    from trasporto import ARMS, DifferentialPeer, kernel_client_pid
    test = runpy.run_path(str(TRANSPORT / "collaudo.py"))
    base = Path("O:/")
    pipe_class = test["load"](base / "BKL046-MARS-DECam-attesta-mailbox-20261203/pipe_locale.py",
                               "5e05286da8fc0c27782b04a3c18153adadbEE86e0f273ee30dd28a0598e06a2d".lower())["LocalPipe"]
    handle_class = test["load"](base / "BKL046-MARS-roundtrip-padre-figlio-v1/identita.py",
                                "3ec43f484c239bdf6d002d1b455fb033baee84c1ba13a2bf324aa92703c15eca")["LiveProcess"]
    address = r"\\.\pipe\BKL046-MARS-PIPE-" + uuid4().hex
    with ExitStack() as stack:
        pipe = stack.enter_context(pipe_class(address))
        pipe.begin_accept()
        child = stack.enter_context(subprocess.Popen(
            [sys.executable, "-I", "-B", "-S", "-u", "-c", test["QFILE_CLIENT"], test["QT_RUNTIME"], address],
            stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE))
        stack.callback(test["stop_fixture"], child)
        handle = stack.enter_context(handle_class(child.pid))
        identity = handle.observe()
        connection = pipe.accept(4)
        assert kernel_client_pid(connection) == child.pid
        javascript = json.loads(subprocess.check_output([NODE, str(ROOT / "collaudo.cjs"),
                                                         str(identity["session"])], timeout=10))
        scope = {"operation": "fixture-operation", "request": "fixture-request", "reservation": "fixture-reservation",
                 "session": identity["session"], "nonce": "a"*32, "descriptorSha256": "b"*64}
        pins = {"original": "bc354fee58fc6a7841f01ef3cba34c4452d41678d3262acdf47e856e923548d1",
                "gradientOnly": "65c94c5a8f71b30212690ead890711f3a855b4ebf50f17d0881d8ca6bd3bf1d6",
                "gradientAndSources": "4a0aa48062c14600c7b28e4e2d32fb546f303b3779a32b7434b5d8d3f6d4a208"}
        peer = DifferentialPeer(connection, handle, scope=scope, launch_facts=identity,
                                invocations={arm: "fixture-" + arm for arm in ARMS}, input_pins=pins,
                                assert_admitted=lambda binding: binding == scope)
        for arm, frame, reply in zip(ARMS, javascript["frames"], javascript["replies"], strict=True):
            wire = frame.encode("ascii")
            child.stdin.write(wire.hex().encode("ascii") + b"\n")
            child.stdin.flush()
            calibrated_pin = sha256((arm + "-calibrated.xisf").encode("ascii")).hexdigest()
            proof = peer.authenticate(arm, calibrated_sha256=calibrated_pin, reply_bytes=reply.encode("ascii"))
            assert proof["arm"] == arm and proof["frameSha256"] == sha256(wire).hexdigest()
        assert kernel_client_pid(connection) == child.pid and handle.observe() == identity
        child.stdin.write(b"finish\n")
        child.stdin.flush()
        assert child.wait(timeout=5) == 0, child.stderr.read().decode(errors="replace")
    result = {"javascriptFramesAcceptedByWindowsParent": len(ARMS),
              "negativeCasesInProducer": javascript["negativeCases"], "originalQtProcessVerified": True,
              "admissionSimulated": True, "nativeExecutions": 0}
    with output.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(result, out, sort_keys=True, indent=2, allow_nan=False)
        out.write("\n")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
