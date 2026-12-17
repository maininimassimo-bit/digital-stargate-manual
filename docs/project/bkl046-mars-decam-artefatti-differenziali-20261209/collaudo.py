"""Verify the publication callback with real NTFS locks and pinned Orion FITS."""

from hashlib import sha256
import json
from pathlib import Path
import runpy
import subprocess
import sys
from tempfile import TemporaryDirectory


ROOT = Path(__file__).resolve().parent
DEPS = {
    "BKL046-MARS-DECam-Custodia-Differenziale-20261209/collaudo.py":
        "899710239fdd86bc3e7a7adcc2306fd6c85d182d78431f45f35185a191542b0d",
    "BKL046-MARS-DECam-Custodia-Differenziale-20261209/verifica_xisf.py":
        "2718f158c560d349e24bacd99b6f52c12b1475ea360c1aea185634c85e8b1835",
    "BKL046-MARS-DECam-Pubblicazione-Differenziale-20261209/pubblica.py":
        "82a90b602542db1a700f312baa8ee38c0abb75c8915b297c194f2a5d1f8b0199",
    "BKL046-MARS-DECam-Callback-Differenziale-20261209/verifica_prodotto.py":
        "37c5f6cde05704bc48529d7bab1c61e1bc8e95b47acc43d06d695f61a5406c8f",
    "BKL046-MARS-DECam-Trasporto-Differenziale-20261209/trasporto.py":
        "a51ab7aeedf302441287a4fbee2b74aeaebd8c824fd70d2de6193bb46ac825af",
}


def main(output, packages, runtime, archive):
    for name, pin in DEPS.items():
        file = ROOT.parent / name
        if sha256(file.read_bytes()).hexdigest() != pin:
            raise ValueError(f"Fixed dependency differs: {file.name}")
    sys.path[:0] = [str((ROOT.parent / source).parent) for source in DEPS]
    sys.path[:0] = [str(runtime.resolve(strict=True)), str(packages.resolve(strict=True))]
    fixture_path = ROOT.parent / next(iter(DEPS))
    fixture = runpy.run_path(str(fixture_path))
    for name, pin in fixture["MODULES"].items():
        if sha256((runtime / name).read_bytes()).hexdigest() != pin:
            raise ValueError(f"Windows custody dependency differs: {name}")
    from artefatti import DifferentialArtifacts, FILES
    from custodia import file_identity
    from trasporto import ARMS, canonical
    from verifica_prodotto import bind_product_verifier
    from verifica_xisf import NS, product, source

    manifest = json.loads((archive / "manifest.json").read_bytes())
    settings = {"operation": "fixture-operation", "reservation": "fixture-reservation",
                "session": 2, "request": "fixture-request"}
    invocations = {arm: "fixture-" + arm for arm in ARMS}
    live = lambda scope: scope == settings
    verify_product = bind_product_verifier(archive, fixture_path.parent / "verifica_xisf.py",
                                          session_scope=settings, invocations=invocations, assert_live=live)

    def read(raw, expected):
        if sha256(raw).hexdigest() != expected:
            raise ValueError("Artifact bytes differ")
        return product(raw)

    def run(case, directory, arms):
        identities = {}
        def attested(slot, kind, _):
            return identities[slot["arm"], kind]
        initial = directory.stat()
        def guard(path):
            current = path.lstat()
            return path == directory and (current.st_dev, current.st_ino) == (initial.st_dev, initial.st_ino)
        store = DifferentialArtifacts(directory, session_scope=settings, invocations=invocations,
                       assert_live=live, assert_directory=guard, attested_identity=attested,
                       verify_product=verify_product, read_xisf=read)
        witnesses = []
        for arm in arms:
            slot = dict(settings, arm=arm, field="Orion", invocation=invocations[arm])
            index = ARMS.index(arm)+1
            entry = manifest["original"] if index == 1 else manifest["variants"][arm]
            header, data = source("Orion", (archive / entry["name"]).read_bytes(), arm=arm)
            targets = {}
            def put(kind, content):
                path = directory / f"stage-{index}-{FILES[kind][0]}"
                path.write_bytes(content)
                identities[arm, kind] = file_identity(path)
                targets[kind] = path
                return {"byteLength": len(content), "sha256": sha256(content).hexdigest()}
            calibrated = put("calibratedImage", fixture["encode"](NS, header, data))
            proof = store.hold_spfc(slot, calibrated["byteLength"], calibrated["sha256"])
            calibration_scope = dict(slot, calibratedImageSha256=calibrated["sha256"])
            calibration = put("calibration", canonical({"scope": calibration_scope,
                    "executeGlobal": True, "isValid": True,
                    "xisfReadback": {"endOrdinal": 4, "sha256": calibrated["sha256"], "scope": calibration_scope}}))
            console = put("console", b"fixture console\n")
            model_header = header.copy()
            if case == "wrong-wcs":
                model_header["CRPIX1"] += 1
            model = put("model", fixture["encode"](NS, model_header, data*0.1))
            record_scope = dict(slot, spfcReceiptSha256=calibration["sha256"])
            reply = {"artifacts": {"calibratedImage": calibrated, "calibration": calibration,
                        "console": console, "model": model},
                     "evidence": {"formatReadback": proof, "nativeOutcome": "MODEL_READ_BACK",
                        "record": {"scope": record_scope, "executeGlobal": True, "isValid": True,
                        "startOrdinal": 5, "endOrdinal": 6, "consoleSha256": console["sha256"]},
                        "modelReadback": {"scope": record_scope, "readWithoutNormalization": True,
                                          "modelSha256": model["sha256"], "endOrdinal": 7}}}
            if case == "wrong-wcs":
                fixture["rejects"](lambda: store.verify_final(slot, reply), "DECAM_ARTIFACT_MODEL_WCS")
            else:
                assert store.verify_final(slot, reply)
            fixture["rejects"](lambda: store.verify_final(slot, reply), "DECAM_ARTIFACT_FINAL_ORDER")
            witnesses.extend(targets.values())
        fixture["rejects"](lambda: store.release_original(lambda _: False), "DECAM_ARTIFACT_EXIT_REQUIRED")
        for target in witnesses:
            result = json.loads(subprocess.check_output([sys.executable, "-I", "-B", "-S", "-c",
                                         fixture["WITNESS"], str(target)]))
            _, errors = result[0]
            assert len(errors) == 3 and set(errors) <= {5, 13, 32}
        store.release_original(lambda observed: observed == settings)
        for target in witnesses:
            with target.open("r+b"):
                pass
        return len(witnesses)

    with TemporaryDirectory() as work:
        counts = {}
        for case, arms in (("success", ARMS), ("wrong-wcs", ("original",))):
            directory = Path(work) / case
            directory.mkdir()
            counts[case] = run(case, directory, arms)
    with output.open("x", encoding="utf-8", newline="\n") as out:
        json.dump({"artifactsRetainedThroughFixtureExit": counts, "shiftedModelWCSRejected": True,
                   "admissionSimulated": True, "nativeExecutions": 0}, out, sort_keys=True, indent=2)
        out.write("\n")


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
