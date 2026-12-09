"""Rehearse the three-arm parent with real Qt, NTFS and pinned inputs."""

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
PLAN = ROOT.parent / "BKL046-MARS-DECam-Piano-Differenziale-20261209/piano.json"
SOURCES = {
    "BKL046-MARS-DECam-Custodia-Differenziale-20261209": {
        "custodia.py": "723d9f9a804f35ad39579790203ba7f3db9a554450c86fc0f2b19cb5360a68a3",
        "collaudo.py": "899710239fdd86bc3e7a7adcc2306fd6c85d182d78431f45f35185a191542b0d",
        "verifica_xisf.py": "2718f158c560d349e24bacd99b6f52c12b1475ea360c1aea185634c85e8b1835"},
    "BKL046-MARS-DECam-Callback-Differenziale-20261209": {
        "verifica_prodotto.py": "37c5f6cde05704bc48529d7bab1c61e1bc8e95b47acc43d06d695f61a5406c8f"},
    "BKL046-MARS-DECam-Trasporto-Differenziale-20261209": {
        "trasporto.py": "a51ab7aeedf302441287a4fbee2b74aeaebd8c824fd70d2de6193bb46ac825af",
        "collaudo.py": "4f3a327547236e80b5b5aa5d244a7363386d142ca4d3e140ef743b12cf8a3a93"},
    "BKL046-MARS-DECam-Pubblicazione-Differenziale-20261209": {
        "pubblica.py": "82a90b602542db1a700f312baa8ee38c0abb75c8915b297c194f2a5d1f8b0199",
        "collaudo.py": "eaf33816319a3990374e3c75cc63adf4f07a93aaf2dd8928c3da15d80e0292e3"},
    "BKL046-MARS-DECam-Produttore-Differenziale-20261209": {
        "produttore.js": "57fd0a1f23d326f3a91b22b6be7c65781a5807f0d5c29325d7e611960ed54e5d"},
    "BKL046-MARS-DECam-Artefatti-Differenziali-20261209": {
        "artefatti.py": "8925a819c75a75953677fbc972f1f65124b5658370227f6954e20a3e814e4fff"},
    "BKL046-MARS-DECam-Pipe-PJSR-Differenziale-20261209": {
        "server.py": "b9e145afd5a45cb25b96249d909efb7bfb52a660dcec3e2c58391eac2e8decfb",
        "ponte.js": "86b5391b57b9276c2666213e80df3501d7c5d286c803a82eb283672eaff25e83"},
}


def check(file, pin):
    if sha256(file.read_bytes()).hexdigest() != pin:
        raise ValueError(f"Fixed dependency differs: {file.name}")


def main(output, packages, runtime, archive):
    for folder, pins in SOURCES.items():
        sys.path.insert(0, str(ROOT.parent / folder))
        for leaf, pin in pins.items():
            check(ROOT.parent / folder / leaf, pin)
    sys.path[:0] = [str(runtime.resolve(strict=True)), str(packages.resolve(strict=True))]
    custody_dir, _, pipe_dir, publication_dir, *_ = SOURCES
    files = runpy.run_path(str(ROOT.parent / custody_dir / "collaudo.py"))
    fixture = runpy.run_path(str(ROOT.parent / pipe_dir / "collaudo.py"))
    publication = runpy.run_path(str(ROOT.parent / publication_dir / "collaudo.py"))
    for name, pin in files["MODULES"].items():
        check(runtime / name, pin)
    from artefatti_integrati import FILES, same_format_proof
    from custodia import file_identity
    from padre import PLAN_SHA, DifferentialParent
    from trasporto import ARMS, canonical
    from verifica_prodotto import bind_product_verifier
    from verifica_xisf import NS, product, source, verify
    check(PLAN, PLAN_SHA)
    plan = json.loads(PLAN.read_bytes())
    base = Path("O:/")
    pipe_class = fixture["load"](base / "BKL046-MARS-DECam-attesta-mailbox-20261203/pipe_locale.py",
                                  "5e05286da8fc0c27782b04a3c18153adadbEE86e0f273ee30dd28a0598e06a2d".lower())["LocalPipe"]
    handle_class = fixture["load"](base / "BKL046-MARS-roundtrip-padre-figlio-v1/identita.py",
                                    "3ec43f484c239bdf6d002d1b455fb033baee84c1ba13a2bf324aa92703c15eca")["LiveProcess"]
    with TemporaryDirectory() as work, ExitStack() as stack:
        directory = Path(work)
        address = r"\\.\pipe\BKL046-MARS-PIPE-" + uuid4().hex
        listener = stack.enter_context(pipe_class(address))
        listener.begin_accept()
        child = stack.enter_context(subprocess.Popen(
            [sys.executable, "-I", "-B", "-S", "-u", "-c", publication["QFILE"], fixture["QT_RUNTIME"], address],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, bufsize=0))
        stack.callback(fixture["stop_fixture"], child)
        handle = stack.enter_context(handle_class(child.pid))
        facts = handle.observe()
        pipe = listener.accept(4)
        scope = {"operation": "fixture-operation", "reservation": uuid4().hex,
                 "session": facts["session"], "request": uuid4().hex}
        run = dict(scope, nonce=uuid4().hex, descriptorSha256=PLAN_SHA)
        slots = {arm: "fixture-" + arm for arm in ARMS}
        ids, case, witnesses = {}, {}, []
        for number, arm in enumerate(ARMS, 1):
            slot = dict(scope, field="Orion", arm=arm, invocation=slots[arm])
            stage = plan["stages"][arm]
            row = stage["spfc"]
            original = (archive / row["inputFits"]).read_bytes()
            header, data = source("Orion", original, arm=arm)

            def put(kind, content):
                path = directory / f"stage-{number}-{FILES[kind][0]}"
                path.write_bytes(content)
                ids[arm, kind] = file_identity(path)
                witnesses.append(path)
                return {"byteLength": len(content), "sha256": sha256(content).hexdigest()}

            xs = files["encode"](NS, header, data)
            calibrated = put("calibratedImage", xs)
            proof = verify("Orion", original, xs, calibrated["sha256"], arm=arm)
            assert same_format_proof(proof, dict(proof, wcsKeywordMaximumArcsec=0))
            assert not same_format_proof(proof, dict(proof, wcsKeywordMaximumArcsec=False))
            assert not same_format_proof(proof, dict(proof, wcsKeywordMaximumArcsec=1e-8))
            calibration_scope = dict(slot, calibratedImageSha256=calibrated["sha256"])
            calibration = put("calibration", canonical({"scope": calibration_scope,
                    "executeGlobal": True, "isValid": True,
                    "xisfReadback": {"endOrdinal": 4, "sha256": calibrated["sha256"], "scope": calibration_scope}}))
            console = put("console", b"fixture console\n")
            model = put("model", files["encode"](NS, header, data*0.1))
            record_scope = dict(calibration_scope, spfcReceiptSha256=calibration["sha256"])
            case[arm] = {"slot": slot, "proof": proof, "refs": {"calibratedImage": calibrated, "calibration": calibration,
                    "console": console, "model": model},
                "evidence": {"formatReadback": proof, "nativeOutcome": "MODEL_READ_BACK",
                    "record": {"scope": record_scope, "executeGlobal": True, "isValid": True,
                               "startOrdinal": 5, "endOrdinal": 6, "consoleSha256": console["sha256"]},
                    "modelReadback": {"scope": record_scope, "readWithoutNormalization": True,
                                      "modelSha256": model["sha256"], "endOrdinal": 7}}}
        specimens = directory / "fixture.json"
        specimens.write_bytes(canonical(case))
        wire = json.loads(subprocess.check_output([publication["NODE"], str(ROOT / "testimone.cjs"),
                         str(specimens), str(PLAN), canonical(run).decode("ascii")], timeout=15))
        verified_spfc = bind_product_verifier(archive, ROOT.parent / custody_dir / "verifica_xisf.py",
                           session_scope=scope, invocations=slots, assert_live=lambda observed: observed == scope)
        initial = directory.stat()

        def guarded_directory(path):
            info = path.lstat()
            return path == directory and (info.st_dev, info.st_ino) == (initial.st_dev, initial.st_ino)

        def read_xisf(raw, pin):
            if sha256(raw).hexdigest() != pin:
                raise ValueError("Held XISF digest differs")
            return product(raw)

        parent = DifferentialParent(pipe, handle, plan_file=PLAN, scope=run, launch_facts=facts,
                    invocations=slots, directory=directory, assert_admitted=lambda binding: binding == run,
                    assert_directory=guarded_directory, attested_identity=lambda slot, kind, _: ids[slot["arm"], kind],
                    verify_product=verified_spfc, read_xisf=read_xisf)

        def transmit():
            for item in wire["events"]:
                if "readJSON" in item:
                    packet = json.loads(item["readJSON"])
                    if packet.get("schema") == "BKL046_DECAM_DIFFERENTIAL_SPFC_PROOF_V1":
                        # The JavaScript client compares parsed numeric values, including 0 and 0.0.
                        proof = packet["proof"]
                        proof["wcsKeywordMaximumArcsec"] = float(proof["wcsKeywordMaximumArcsec"])
                    payload = canonical(packet)
                    event = {"read": (f"{len(payload):04x}".encode("ascii")+payload).hex()}
                else:
                    event = {"write": item["writeHex"]}
                child.stdin.write(canonical(event) + b"\n")
                child.stdin.flush()

        try:
            with ThreadPoolExecutor(max_workers=1) as pool:
                send = pool.submit(transmit)
                try:
                    stages = parent.run(wire["requests"])
                except BaseException:
                    fixture["stop_fixture"](child)
                    raise
                send.result(timeout=5)
        except BaseException:
            fixture["stop_fixture"](child)
            parent.release_original(lambda observed: observed == scope
                                    and handle.api.WaitForSingleObject(handle.handle, 0) == 0)
            raise
        assert [row["arm"] for row in stages] == list(ARMS) and all(row["modelReviewed"] for row in stages)
        assert handle.observe() == facts

        def confirm_exit(observed):
            return observed == scope and handle.api.WaitForSingleObject(handle.handle, 0) == 0 and child.poll() == 0

        files["rejects"](lambda: parent.release_original(confirm_exit), "DECAM_ARTIFACT_EXIT_REQUIRED")
        for target in witnesses:
            checks = json.loads(subprocess.check_output([sys.executable, "-I", "-B", "-S", "-c",
                                files["WITNESS"], str(target)]))
            assert len(checks[0][1]) == 3 and set(checks[0][1]) <= {5, 13, 32}
        child.stdin.close()
        assert child.wait(timeout=5) == 0, child.stderr.read().decode(errors="replace")
        acknowledgements = child.stdout.read().splitlines()
        assert acknowledgements == [b"ACK_OK"]*8
        parent.release_original(confirm_exit)
        for target in witnesses:
            with target.open("r+b"):
                pass
        result = {"stagesReviewed": len(stages), "publishedReplies": 3, "wireAcknowledgements": len(acknowledgements),
                  "filesRetainedUntilOriginalProcessExit": len(witnesses), "admissionSimulated": True,
                  "producerPixelsSimulated": True, "nativeExecutions": 0}
    with output.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(result, out, sort_keys=True, indent=2, allow_nan=False)
        out.write("\n")


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
