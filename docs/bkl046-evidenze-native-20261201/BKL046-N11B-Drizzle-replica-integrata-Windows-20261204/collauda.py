from contextlib import contextmanager, ExitStack
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import sys
import tempfile
import time
from types import SimpleNamespace
from zipfile import ZipFile


HERE = Path(__file__).resolve().parent
BASE = HERE.parent
PINS = {
    # SHA-256 of the separately verified modules.
    "BKL046-N11B-Drizzle-adattatore-nativo-R4-20261204/adattatore.py": "30562ab0fc7336fa2daee8eb952898a542f3f12044c7e8baa6fbb925df654084",
    "BKL046-N11B-Drizzle-supervisore-registro-PJSR-20261204/supervisore.py": "d3c20218ea641dc1b5772076277988fe3f11a0071af3d95e6bcbc29db1df306f",
    "BKL046-N11B-Drizzle-supervisore-registro-PJSR-20261204/leggi_registro.py": "04243ef217802285ef41ea65c3a782ac3913f72b1c6e9813b3a4779938591107",
    "BKL046-N11B-Drizzle-console-finestra-20261204/osserva.py": "afceb32c4b2e0efe380af77e0ddfbcaa133c5b1df92467d94426da1a0872a303",
    "BKL046-N11B-Drizzle-custodia-evidenze-Windows-20261204/custodisci.py": "7f25b161f4f01be6fdcdd2194175d484bf7a23958c142c892e93ee96ad269f6c",
    "BKL046-N11B-Drizzle-collegamento-Windows-20261204/collega.py": "fdda1bf37641a13e33e3fc5f5e0d21b39c1bef3dc5b7c134f0e86fa9ff209b3d",
    "BKL046-N11B-Drizzle-archivio-evidenze-20261204/archivia.py": "614433c677c84da2397f3af04dbcbd7965e3b6690b9358443e512be5ea8cb5d5",
    "BKL046-Orion-XDRZ-DQ-finestra-R4-20261204/collauda.py": "e29efddeac25ed1b4fcc2e59c0e2fcad50d42fa6987fcdff8e08b8105daf63b4",
}


def load(relative):
    path = BASE / relative
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != PINS[relative]:
        raise ValueError(f"DEPENDENCY_PIN:{path.name}")
    namespace = {"__file__": str(path)}
    exec(compile(raw, str(path), "exec"), namespace)
    return namespace


def digest(raw):
    return sha256(raw).hexdigest()


def utc():
    return datetime.now(timezone.utc).isoformat()


def run_case(mod, context, archive_folder, *, case, scratch):
    adapter, host_seq, log_reader, observer, files, bridge, archive_lib, windows = mod
    _, q, _, _ = context
    records, setup, _ = adapter["fixture"](context, "detector")
    frame = setup["frame"]
    pin = setup["stage_pin"]
    stage = scratch / "stage"
    stage.mkdir()
    stage_id = files["pin_stage"](stage)
    launch = []
    calls = []
    Original, Owned, API = windows["prepared_windows"]()
    gui = windows["pinned"](BASE / "BKL046-Orion-XDRZ-DQ-finestra-R4-20261204" / "finestra.ps1",
                            windows["GUI"]).decode("ascii")
    api = API()
    arch = archive_lib["Archive"](archive_folder, frame["reservation"], lambda: calls.append("archiveChecked"))

    @contextmanager
    def owned_start(command):
        assert command == ("witness only",)
        with ExitStack() as stack:
            child, paths, hwnd = windows["launch_window"](None, stack, scratch / "original", gui)
            decoy, _, other_hwnd = windows["launch_window"](None, stack, scratch / "decoy", gui)
            owner = Original(SimpleNamespace(child=child))
            unrelated = Owned(Original(SimpleNamespace(child=decoy)))
            identity = Owned(owner).identity
            assert identity["hwnd"] == hwnd and unrelated._same() == other_hwnd
            launch.append((paths, owner, identity))

            def observe():
                facts = owner._facts()
                assert not facts["exited"]
                return dict(setup["native"], pid=facts["pid"], creationFiletime=facts["creationFiletime"],
                            session=identity["session"])

            def finish():
                code = child.wait(timeout=10)
                facts = owner._facts()
                assert code == facts["exitCode"] == 0 and unrelated._same() == other_hwnd
                tick = facts["exitFiletime"]
                calls.append("exit")
                return dict(setup["native"], pid=facts["pid"], creationFiletime=facts["creationFiletime"],
                            session=identity["session"], state="ORIGINAL_HANDLE_EXIT_OBSERVED",
                            originalHandleExitCode=code, popenExitAfter=code,
                            originalHandleExitFiletime=str(tick))

            yield SimpleNamespace(observe=observe, wait_original_exit=finish)

    def publish(baseline, expected, spec, spec_pin, native, refresh):
        assert baseline == records and expected == frame and spec == setup["stage"] and spec_pin == pin
        assert refresh() == native
        calls.append("fixtureTicket")
        paths, _, identity = launch[0]
        doc = q["decode"](setup["native_receipt"])
        binding = dict(doc["binding"], **{key: identity[key] for key in ("pid", "creationFiletime", "session")})
        receipt = q["encode"](dict(doc, binding=binding))
        text = f"DSG_N11B_WAIT {frame['reservation']} {binding['entrySha256']}\n"
        text += f"DSG_N11B_DONE {frame['reservation']} {binding['entrySha256']} {digest(receipt)}"
        raw = "\r\n".join("[UTC fixture] " + line for line in text.splitlines()).encode()
        seal = q["encode"](dict(schema="BKL046_N11B_CONSOLE_EVIDENCE_V1", mode="NATIVE_CAPTURE",
                                binding=binding, transcriptBytes=len(raw), transcriptSha256=digest(raw),
                                receiptSha256=digest(receipt)))
        (stage/"receipt.json").write_bytes(receipt)
        (stage/"console.bin").write_bytes(raw + (b" " if case == "altered_log" else b""))
        (stage/"console-evidence.json").write_bytes(seal)
        paths["MarkerPath"].write_text(text, encoding="ascii")
        window = Owned(launch[0][1])
        deadline = time.monotonic() + 4
        while time.monotonic() < deadline:
            if windows["console"](api, window) == text:
                return
            time.sleep(.025)
        raise ValueError("FIXTURE_MARKERS_TIMEOUT")

    @contextmanager
    def held(_process):
        with bridge["hold_evidence"](stage=stage, stage_id=stage_id, custody=files["hold"],
                process=launch[0][1], window_factory=Owned,
                read_owned_console=lambda window: windows["console"](api, window)) as live:
            close = live.close_original_once

            def traced_close():
                calls.append("close")
                close()

            live.close_original_once = traced_close
            yield live

    def close_permitted(*_):
        calls.append("policy")
        return case != "close_refused"

    def persist_terminal(result):
        calls.append("terminal")
        return arch.persist_terminal(result)

    host = SimpleNamespace(live_records=lambda: records, command=lambda *_: ("witness only",), utc_now=utc,
                           start_owned=owned_start, publish_ticket=publish, hold_evidence=held,
                           persist_capture=arch.persist_capture, close_permitted=close_permitted,
                           persist_terminal=persist_terminal)
    try:
        result = host_seq["supervise"](adapter=adapter, observer=observer, verify_log=log_reader["verify_log"],
                                       context=context, stage_raw=setup["stage"], stage_pin=pin,
                                       frame=frame, host=host)
    except ValueError as exc:
        expected = {"altered_log":"N11B_PJSR_LOG_DIGEST", "close_refused":"N11B_SEQUENCE_CLOSE_AUTHORITY"}
        assert case in expected and str(exc) == expected[case], (case, str(exc))
        assert not any(action in calls for action in ("close", "exit", "terminal"))
        assert not list(archive_folder.glob("*terminal.json"))
        assert bool(list(archive_folder.glob("*capture.zip"))) == (case == "close_refused")
        return {"case": case, "refusal": str(exc), "closeSent": False}
    assert case == "success" and calls.count("close") == calls.count("exit") == calls.count("terminal") == 1
    assert result["sameOriginalExitedZero"] and not result["normalCommonReleaseAuthorized"]
    capture, = archive_folder.glob("*capture.zip")
    terminal, = archive_folder.glob("*terminal.json")
    archived = json.loads(terminal.read_bytes())
    assert archived["captureSha256"] == digest(capture.read_bytes())
    with ZipFile(capture) as packet:
        members = json.loads(packet.read("manifest.json"))["files"]
        assert all(digest(packet.read(name)) == row["sha256"] for name, row in members.items())
    return {"case": case, "captureMembers": len(members), "closeSent": True, "exitObserved": True,
            "terminalLinkedToCapture": True}


def main():
    report = Path(sys.argv[1])
    modules = tuple(load(relative) for relative in PINS)
    context = modules[0]["load"](Path("O:/BKL046-ACS-WFC-runtime-7.2.0"))
    outcomes = []
    with tempfile.TemporaryDirectory(prefix="n11b-replica-", dir="O:/") as scratch, \
            tempfile.TemporaryDirectory(prefix="n11b-arch-replica-", dir=report.parent) as temp_archive:
        for case in ("success", "altered_log", "close_refused"):
            stage = Path(scratch) / case
            dest = Path(temp_archive).resolve(strict=True) / case
            stage.mkdir()
            dest.mkdir()
            outcomes.append(run_case(modules, context, dest, case=case, scratch=stage))
    result = dict(schema="BKL046_N11B_CUSTODY_TO_ARCHIVE_REPLICA_V1", cases=outcomes,
                  realWinFormsAndWindowsHandles=True, numericAndAdmissionInputsSimulated=True,
                  canonicalAdmission=False, nativePixInsightExecuted=False, scientificClosures=0)
    with report.open("x", encoding="utf-8") as output:
        json.dump(result, output, indent=2)
        output.write("\n")
    print(json.dumps(result))


if __name__ == "__main__":
    main()
