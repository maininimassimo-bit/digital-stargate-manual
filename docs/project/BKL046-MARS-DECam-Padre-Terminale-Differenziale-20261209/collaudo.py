"""Rehearse the three-arm parent with real Qt, NTFS and pinned inputs."""

from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
from hashlib import sha256
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import monotonic, sleep
from types import ModuleType
from uuid import uuid4
import xml.etree.ElementTree as ET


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


def module(name, file, pin):
    check(file, pin)
    loaded = ModuleType(name)
    loaded.__file__ = str(file)
    sys.modules[name] = loaded
    exec(compile(file.read_bytes(), str(file), "exec"), loaded.__dict__)
    return loaded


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
    sys.path[:0] = [str(ROOT), str(ROOT.parent/"BKL046-MARS-DECam-Profilo-Nativo-Differenziale-20261209")]
    from artefatti import FILES, same_format_proof
    from custodia import file_identity
    from padre import PLAN_SHA, DifferentialScientificParent
    from terminale import OPERATION
    from trasporto import ARMS, canonical
    from verifica_prodotto import bind_product_verifier
    from verifica_xisf import NS, product, source, verify
    close_folder = ROOT.parent/"BKL046-MARS-DECam-Terminale-Differenziale-20261209"
    sys.path.append(str(close_folder))
    from chiusura import DifferentialClose, millis
    from finestra import wait_window_gone, window_call
    ui = module("qt_close_fixture", ROOT.parent/"BKL046-MARS-DECam-chiusura-custodita-20261203/testimone.py",
                "7d8e6a644a8814165bd644cc59ce21e565b26ed5ce3f5f23b5d7c9432fd49039")
    check(PLAN, PLAN_SHA)
    plan = json.loads(PLAN.read_bytes())
    base = Path("O:/")
    pipe_class = fixture["load"](base / "BKL046-MARS-DECam-attesta-mailbox-20261203/pipe_locale.py",
                                  "5e05286da8fc0c27782b04a3c18153adadbEE86e0f273ee30dd28a0598e06a2d".lower())["LocalPipe"]
    handle_class = fixture["load"](base / "BKL046-MARS-roundtrip-padre-figlio-v1/identita.py",
                                    "3ec43f484c239bdf6d002d1b455fb033baee84c1ba13a2bf324aa92703c15eca")["LiveProcess"]
    verifier = module("verifica", base/"BKL046-MARS-DECam-profilo-XSPD-20261203/verifica.py",
                      "bc6d42c7ad354aa4f347223deef067c3c4655a1f250bd7c3b7de4a506741c88e")
    ProfilePipe = module("transcript_profile", ROOT.parent/"BKL046-MARS-DECam-profilo-pipe-20261203/profilo_padre.py",
                         "6ca20d92be784e430435a15f742f44e9de827f24448c25ff2ef40b65120ccda2").ProfilePipe
    old_profile = ROOT.parent/"BKL046-MARS-DECam-profilo-Gaia-XSPD-20261203"
    settings = verifier.pinned(old_profile/"settings-candidata.json", plan["settingsSha256"])
    fragment = verifier.pinned(old_profile/"decam-fragment.xspd",
                               json.loads(settings)["spectralBinding"]["spectralFragmentSha256"])
    factory = verifier.pinned(Path("C:/Program Files/PixInsight/library/filters.xspd"), verifier.FACTORY)
    csv, curve = verifier.source_csv(), verifier.implementation()
    tree = ET.fromstring(factory)
    tree.append(next(ET.fromstring(fragment).iter(curve["FILTER"])))
    after = ET.tostring(tree)
    spectral = verifier.check_exports(factory, factory, after, fragment, csv, curve)
    pins = dict(settingsSha256=plan["settingsSha256"], catalogSha256=spectral["readbackCatalogSha256"])
    exports = {key:spectral[key] for key in ("baselineCatalogSha256", "readbackCatalogSha256")}
    with TemporaryDirectory(prefix="decam-parent-terminal-",dir="O:/") as work, ExitStack() as stack:
        reservation = str(uuid4())
        directory = Path(work)/reservation
        directory.mkdir()
        address = r"\\.\pipe\BKL046-MARS-PIPE-" + uuid4().hex
        listener = stack.enter_context(pipe_class(address))
        listener.begin_accept()
        worker = publication["QFILE"].replace("app=QCoreApplication([])\n","")
        gui = ui.GUI.replace("27000","90000")
        child = stack.enter_context(subprocess.Popen(
            [sys.executable, "-I", "-B", "-S", "-u", "-c", gui, fixture["QT_RUNTIME"], address,
             str(directory),worker],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, bufsize=0))
        stack.callback(fixture["stop_fixture"], child)
        handle = stack.enter_context(handle_class(child.pid))
        facts = handle.observe()
        pipe = listener.accept(4)
        scope = {"operation": OPERATION, "reservation": reservation,
                 "session": facts["session"], "request": uuid4().hex}
        run = dict(scope, nonce=uuid4().hex, descriptorSha256=PLAN_SHA)
        slots = {arm: "fixture-" + arm for arm in ARMS}
        for name,value in (("filters-before.xspd",factory),("filters-after.xspd",after),("decam-fragment.xspd",fragment)):
            (directory/name).write_bytes(value)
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
            calibration_scope = dict(slot, calibratedImageSha256=calibrated["sha256"], **pins)
            calibration = put("calibration", canonical({"scope": calibration_scope,
                    "executeGlobal": True, "isValid": True,
                    "configuredGaiaSha256":plan["configuredGaiaSha256"],"filterExports":exports,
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
        wire = json.loads(subprocess.check_output([publication["NODE"],
                         str(ROOT.parent/"BKL046-MARS-DECam-Padre-Differenziale-20261209/testimone.cjs"),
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

        def verify_profile(connection, peer):
            return ProfilePipe(connection,peer,directory=directory,scope=scope,settings=settings,
                               settings_sha256=plan["settingsSha256"],gaia_sha256=plan["configuredGaiaSha256"],
                               fragment_sha256=sha256(fragment).hexdigest(),descriptor_sha256=PLAN_SHA,
                               nonce=run["nonce"],factory=factory,csv=csv,curve=curve,
                               assert_custody=lambda:guarded_directory(directory))

        parent = DifferentialScientificParent(pipe, handle, plan_file=PLAN, scope=run, launch_facts=facts,
                    invocations=slots, directory=directory, assert_admitted=lambda binding: binding == run,
                    assert_directory=guarded_directory, attested_identity=lambda slot, kind, _: ids[slot["arm"], kind],
                    verify_product=verified_spfc, read_xisf=read_xisf, binding_sha256="7"*64, make_profile=verify_profile)

        def transmit():
            def send(payload):
                child.stdin.write(canonical(payload)+b"\n")
                child.stdin.flush()
            def pair(frame, proof):
                raw = canonical(frame)
                send({"write":raw.hex()})
                payload = canonical(dict(proof=proof, requestSha256=sha256(raw).hexdigest()))
                send({"read":(f"{len(payload):04x}".encode("ascii")+payload).hex()})
            def ref(raw):
                return dict(byteLength=len(raw), sha256=sha256(raw).hexdigest())
            base_profile = dict(run, slot=221)
            pair(dict(base_profile,schema="BKL046_DECAM_PROFILE_BEFORE_V1",before=ref(factory),fragment=ref(fragment),
                      configuredGaiaSha256=plan["configuredGaiaSha256"]), True)
            pair(dict(base_profile,schema="BKL046_DECAM_PROFILE_AFTER_V1",after=ref(after),
                      baselineCatalogSha256=sha256(factory).hexdigest()),spectral)
            pair(dict(base_profile,schema="BKL046_DECAM_PROFILE_CONFIRM_V1",settingsSha256=plan["settingsSha256"],
                      configuredGaiaSha256=plan["configuredGaiaSha256"],**exports),True)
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
                send(event)

        try:
            with ThreadPoolExecutor(max_workers=1) as pool:
                send = pool.submit(transmit)
                try:
                    receipt = parent.run()
                except BaseException:
                    fixture["stop_fixture"](child)
                    raise
                send.result(timeout=5)
        except BaseException:
            fixture["stop_fixture"](child)
            parent.release_original(lambda observed: observed == scope
                                    and handle.api.WaitForSingleObject(handle.handle, 0) == 0)
            raise
        stages = receipt["observed"]["stages"]
        assert [row["arm"] for row in stages] == list(ARMS) and all(row["outcome"]=="MODEL_READ_BACK" for row in stages)
        assert {row["arm"]:row["requestSha256"] for row in stages} == wire["requests"]
        assert parent.observe() == receipt
        assert handle.observe() == facts

        def confirm_exit(observed):
            return observed == scope and handle.api.WaitForSingleObject(handle.handle, 0) == 0 and child.poll() == 0

        files["rejects"](lambda: parent.release_original(confirm_exit), "DECAM_PARENT_DIFFERENTIAL_EXIT_REQUIRED")
        witnesses.extend((directory/f"stage-{number}-{kind}.json")
                         for number in range(1,4) for kind in ("request","reply"))
        witnesses.append(directory/"decam-terminal.json")
        for target in witnesses:
            checks = json.loads(subprocess.check_output([sys.executable, "-I", "-B", "-S", "-c",
                                files["WITNESS"], str(target)]))
            assert len(checks[0][1]) == 3 and set(checks[0][1]) <= {5, 13, 32}
        child.stdin.close()
        deadline = monotonic()+6
        while not (directory/"wire-finished").is_file() and child.poll() is None and monotonic()<deadline:
            sleep(.025)
        assert (directory/"wire-finished").is_file() and not (directory/"wire-error").exists()
        window = json.loads((directory/"window.json").read_bytes())
        assert window["pid"] == child.pid
        registry = directory/"registry-fixture"
        registry.mkdir()
        with handle_class(os.getpid()) as current:
            parent_filetime=current.observe()["creationFiletime"]
        hash_of = lambda raw:sha256(raw).hexdigest()
        active = canonical(dict(protocol="DSG_PI_SERIAL_V1",operation=OPERATION,
                                reservation=reservation,milestone="BKL-046",coordinatorPid=111,startedUTC="fixture"))
        original_record = canonical(dict(pid=os.getpid(),creationFiletime=int(parent_filetime),callerPid=os.getppid()))
        for prefix,raw in (("active.json",active),(reservation+"-acquired.json",active),
                           (reservation+"-original.json",original_record)):
            (registry/prefix).write_bytes(raw)
        image_sha=hash_of(Path(facts["exe"]).read_bytes())
        win_target=dict(operation=OPERATION,reservation=reservation,request=run["nonce"],
                        scientificRequest=scope["request"],descriptorSha256=PLAN_SHA,claimSha256="7"*64,
                        pid=child.pid,hwnd=window["hwnd"],session=facts["session"],
                        creationFiletime=facts["creationFiletime"],imageSha256=image_sha,
                        title="DSG DECam testimone integrato",registry=str(registry),acquiredSha256=hash_of(active),
                        originalSha256=hash_of(original_record),callerPid=os.getppid(),parentPid=os.getpid(),
                        parentCreationFiletime=parent_filetime)
        from artefatti import NativeReadLocks
        closer=DifferentialClose(window_call=window_call,wait_window_gone=wait_window_gone,open_locks=NativeReadLocks)
        child_process_handle=int(child._handle)
        def verify_exit():
            child.wait(timeout=8)
            return ui.inspect_handle(child, child_process_handle, image_sha)
        try:
            closed=closer.run(terminal=parent,directory=directory,target=win_target,
                observe_original=lambda:ui.inspect_handle(child,child_process_handle,image_sha),
                authorize=lambda target:dict(target,expiresMs=millis()+20000),
                consume=lambda permit,target:all(permit[key]==value for key,value in target.items()),
                check_custody=lambda:guarded_directory(directory) and handle.observe()==facts,
                wait_original_exit=verify_exit,verify_after_exit=lambda:confirm_exit(scope))
        except BaseException:
            fixture["stop_fixture"](child)
            exited=lambda:handle.api.WaitForSingleObject(handle.handle,0)==0
            if closer._locks is not None:
                closer.release_after_exit(exited)
            parent.release_original(lambda _:exited())
            raise
        assert closed["exitCode"]==0 and closed["windowGone"]
        acknowledgements = child.stdout.read().splitlines()
        assert acknowledgements == [b"ACK_OK"]*11
        parent.release_original(confirm_exit)
        for target in witnesses:
            with target.open("r+b"):
                pass
        result = {"stagesReviewed": len(stages), "publishedReplies": 3, "wireAcknowledgements": len(acknowledgements),
                  "terminalSha256":receipt["receiptSha256"],"profileAndScienceOriginalPipe":True,
                  "originalQtWindowClosedOrdinarily":True,"closeAuthoritySimulated":True,
                  "verifiedOriginalExitCode":closed["exitCode"],"frameSha256":closed["frameSha256"],
                  "filesRetainedUntilOriginalProcessExit": len(witnesses), "admissionSimulated": True,
                  "producerPixelsSimulated": True, "nativeExecutions": 0}
    with output.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(result, out, sort_keys=True, indent=2, allow_nan=False)
        out.write("\n")


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
