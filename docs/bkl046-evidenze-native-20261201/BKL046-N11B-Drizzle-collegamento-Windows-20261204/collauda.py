from contextlib import ExitStack
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys
import tempfile
import time
from types import SimpleNamespace
from uuid import uuid4


HERE = Path(__file__).resolve().parent
BASE = HERE.parent
WINDOWS = BASE / "BKL046-Orion-XDRZ-DQ-finestra-R4-20261204"
TRANSCRIPT = BASE / "BKL046-N11B-Drizzle-supervisore-registro-PJSR-20261204"
CUSTODY = BASE / "BKL046-N11B-Drizzle-custodia-evidenze-Windows-20261204"


def pin(path, expected):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != expected:
        raise ValueError("FIXTURE_SOURCE_PIN")
    return raw


def json_bytes(doc):
    return json.dumps(doc, sort_keys=True).encode("ascii")


def digest(raw):
    return sha256(raw).hexdigest()


def fixture(root, helpers, custody, connectors, *, altered):
    bridge, observer, verify = connectors
    Original, Owned, Windows = helpers["prepared_windows"]()
    gui = helpers["pinned"](WINDOWS / "finestra.ps1", helpers["GUI"]).decode("ascii")
    api = Windows()
    with ExitStack() as stack:
        child, paths, hwnd = helpers["launch_window"](None, stack, root / "original", gui)
        other, _, other_hwnd = helpers["launch_window"](None, stack, root / "decoy", gui)
        process = Original(SimpleNamespace(child=child))
        decoy = Owned(Original(SimpleNamespace(child=other)))
        stage = root / "stage"
        stage.mkdir()
        stage_id = custody["pin_stage"](stage)
        receipt = json_bytes({"scope": "Windows witness fixture", "simulatedNumericalReceipt": True})
        reservation = str(uuid4())
        entry = "b" * 64
        marker_binding = dict(reservation=reservation, entrySha256=entry, receiptSha256=digest(receipt))
        text = f"DSG_N11B_WAIT {reservation} {entry}\nDSG_N11B_DONE {reservation} {entry} {digest(receipt)}"
        raw = "\r\n".join("[UTC fixture] " + line for line in text.splitlines()).encode()
        identity = Owned(process).identity
        binding = dict(identity, reservation=reservation, entrySha256=entry)
        seal = json_bytes(dict(schema="BKL046_N11B_CONSOLE_EVIDENCE_V1", mode="NATIVE_CAPTURE",
                               binding=binding, receiptSha256=digest(receipt),
                               transcriptSha256=digest(raw), transcriptBytes=len(raw)))
        for name, content in (("receipt.json", receipt), ("console.bin", raw + (b" " if altered else b"")),
                              ("console-evidence.json", seal)):
            (stage / name).write_bytes(content)
        paths["MarkerPath"].write_text(text, encoding="ascii")
        with bridge(stage=stage, stage_id=stage_id, custody=custody["hold"], process=process,
                    window_factory=Owned, read_owned_console=lambda window: helpers["console"](api, window)) as live:
            assert live.snapshot()["hwnd"] == hwnd and decoy._same() == other_hwnd
            log, log_seal = live.read_pjsr_log()
            try:
                log_proof = verify(log, log_seal, binding, live.read_receipt(), observer["transcript"])
            except ValueError as exc:
                assert altered and str(exc) == "N11B_PJSR_LOG_DIGEST"
                assert child.poll() is None and live.snapshot()["hwnd"] == hwnd
                return dict(logTamperRejected=True, closeSent=False)
            assert not altered
            deadline = time.monotonic() + 4
            while time.monotonic() < deadline:
                if live.read_console() == text:
                    break
                time.sleep(.025)
            proof, copied, frame = observer["evidence"](identity=live.snapshot(), snapshot=live.snapshot,
                read_text=live.read_console, capture=live.capture, receipt_raw=live.read_receipt(),
                binding=marker_binding)
            assert observer["before_close"](proof, snapshot=live.snapshot, read_text=live.read_console,
                                             receipt_raw=live.read_receipt())
            assert (log, log_seal) == live.read_pjsr_log() and log_proof["transcriptSha256"] == digest(log)
            assert copied == text and digest(frame) == proof["frameSha256"]
            live.close_original_once()
            assert child.wait(timeout=10) == 0 and process._facts()["exitCode"] == 0
            assert decoy._same() == other_hwnd and (log, log_seal) == live.read_pjsr_log()
            return dict(originalCaptured=True, markersVerified=True, witnessExitObserved=True,
                        decoySurvived=True, closeSent=True, framePixels=proof["framePixels"])


def main():
    report = Path(sys.argv[1])
    path = WINDOWS / "collauda.py"
    helpers = dict(__file__=str(path))
    exec(compile(pin(path, "e29efddeac25ed1b4fcc2e59c0e2fcad50d42fa6987fcdff8e08b8105daf63b4"), str(path), "exec"), helpers)
    def module(path, expected):
        namespace = {"__file__": str(path)}
        exec(compile(pin(path, expected), str(path), "exec"), namespace)
        return namespace

    custody = module(CUSTODY / "custodisci.py",
                     "7f25b161f4f01be6fdcdd2194175d484bf7a23958c142c892e93ee96ad269f6c")
    observer = module(BASE / "BKL046-N11B-Drizzle-console-finestra-20261204" / "osserva.py",
                      "afceb32c4b2e0efe380af77e0ddfbcaa133c5b1df92467d94426da1a0872a303")
    verify = module(TRANSCRIPT / "leggi_registro.py",
                    "04243ef217802285ef41ea65c3a782ac3913f72b1c6e9813b3a4779938591107")["verify_log"]
    bridge = runpy.run_path(str(HERE / "collega.py"))["hold_evidence"]
    with tempfile.TemporaryDirectory(prefix="bkl046-n11b-glue-", dir="O:/") as scratch:
        results = []
        for sequence in (1, 2):
            outcomes = []
            for label, altered in (("positive", False), ("negative", True)):
                root = Path(scratch) / f"{sequence}-{label}"
                root.mkdir()
                outcomes.append(fixture(root, helpers, custody, (bridge, observer, verify), altered=altered))
            results.append(outcomes)
    assert results[0] == results[1]
    result = dict(schema="BKL046_N11B_WINFORMS_CUSTODY_INTEGRATION_V1", iterations=2,
                  cases=results[0], nativePixInsightExecuted=False, canonicalAdmissionRequested=False,
                  scope="Real Windows handles and WinForms windows; simulated transcript and numeric receipt")
    with report.open("x", encoding="utf-8") as output:
        json.dump(result, output, indent=2)
        output.write("\n")
    print(json.dumps(result))


if __name__ == "__main__":
    main()
