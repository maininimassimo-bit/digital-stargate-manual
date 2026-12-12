from hashlib import file_digest, sha256
import json
from pathlib import Path
import stat
import sys
from zipfile import ZipFile, ZipInfo

STORE, APP, REGISTRY, OUTPUT = map(Path, sys.argv[1:])
PLAN = "BKL046-MARS-ZTF-piano-scientifico-20261203"
GAIA = "BKL046-MARS-ZTF-inventario-Gaia-SP-20261204"
CONES = "BKL046-MARS-ZTF-Gaia-controllo-coni-20261204"
PROBE = "BKL046-MARS-ZTF-Gaia-sonda-revisione-20261204"
MATCH = "BKL046-MARS-ZTF-Gaia-abbinamento-20261204"
CRITERIA = "BKL046-MARS-ZTF-criteri-revisione-20261204"
BINDING = "BKL046-MARS-ZTF-legame-SPFC-20261204"
EXPECTED_APP = {
    "bin/PixInsight.exe": "76D2339130B58BE3D112B66CAFC578D9F859D80C96842B2BA2DFBBDCDC8B2943".lower(),
    "bin/Gaia-pxm.dll": "dcfe138512bca597647a39fb78f48f70e978d4a2bd714c904357293c9821fcb5",
    "bin/ImageCalibration-pxm.dll": "e2beeedd2c607a065142e87e120276299eeff580861513e0cacb846e333ae095",
    "bin/GradientCorrection-pxm.dll": "57f20ddd1328da56bb7a0b7d70bf3a0c287fde802a84f1868411be69993ea26d",
    "bin/GradientDomain-pxm.dll": "9c3ce8c46141ae9499d34ddc1d0d59f26278da3fe3e9cffd1629edcdeab9069a",
    "src/scripts/AstrometricRegistration/AstrometricRegistrationEngine.js":
        "be6aef58f85ce86cd174bf6354529fc43a63acb598aae543f5cff7541284182a",
    "src/scripts/AperturePhotometry/AperturePhotometryCatalogs.js":
        "08a1da285adb883796f69a5e704328e849dd7975c0830139f6b219121e558448",
    "library/filters.xspd": "f74d3f6dbfe4e23a6a0dc6211a91b2e0e2de1733b3a6f4bde764fe571795d372",
}
EXPECTED_R4 = {
    "CURRENT.json": "da446f4272522fd192f6de3dab61fb63b22a0f4f8491772ae4475ca0cb2518dd",
    "MANIFEST-R4.json": "61d38f0160ba2650cea167e7e1a5fbe5af1d4b448ddc085f2f8845f36e7a4150",
    "coordinator.py": "d09aab4e9e1d20841503dbd6f4a520b7a2d4b738eeB06adecd339f7cf59b2335".lower(),
}


def encode(value):
    return json.dumps(value, sort_keys=True, indent=2, allow_nan=False).encode("ascii")+b"\n"


def file_record(root, name, pin=None, count=None):
    if Path(name).is_absolute() or ".." in Path(name).parts:
        raise ValueError(f"Unbounded subject path: {name}")
    path = root / name
    before = path.stat(follow_symlinks=False)
    if not stat.S_ISREG(before.st_mode) or before.st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT:
        raise ValueError(f"Unexpected subject object: {name}")
    if count is not None and before.st_size != count:
        raise ValueError(f"Wrong length: {name}")
    with path.open("rb") as stream:
        actual = file_digest(stream, "sha256").hexdigest()
    after = path.stat(follow_symlinks=False)
    if (before.st_dev, before.st_ino, before.st_size, before.st_mtime_ns) != (
            after.st_dev, after.st_ino, after.st_size, after.st_mtime_ns):
        raise ValueError(f"Changed during read: {name}")
    if pin is not None and actual != pin:
        raise ValueError(f"Hash differs: {name}")
    return dict(path=name, byteLength=before.st_size, sha256=actual)


def json_record(folder, name, pin):
    rel = f"{folder}/{name}"
    record = file_record(STORE, rel, pin)
    raw = (STORE/rel).read_bytes()
    if sha256(raw).hexdigest() != pin:
        raise ValueError(f"JSON changed: {rel}")
    return record, json.loads(raw)


def main():
    stable = []
    reports = {}
    evidence = (
        (PLAN, "piano.json", "546e083275b4eb6e3087f76826c18f41f1f29121e0942f95a8dd8c0eb71bb8ef"),
        (GAIA, "riscontro.json", "8808c6c15868f9f0e43a0dacc81cab521b741153b1821915f6b867bd80e15e8d"),
        (BINDING, "riscontro.json", "ecf0ca288eae41d5e1147067d0afaaccb7236440a6fa051c8294d9d16f52c008"),
        (CRITERIA, "criteri.json", "c8e244f89bedd2fdc142a3cc108442d776c6a4a8a905f64cbc05cb0be9251e81"),
        (CONES, "riscontro.json", "16e25c942c6e409cc0b70bfebcd245d1abf5a8133e5c0a5342054c8b94b9c740"),
        (PROBE, "riscontro.json", "f934dc4e3d2169a042a15b48a8ff6c17933a0ab7f8d4a239e66a3588d1d88784"),
        (MATCH, "riscontro.json", "7419a3b635bea8a3686a4db73f7abdf24e5b9bc0004b4868673190bbd2c0a60a"),
    )
    for folder, name, pin in evidence:
        record, reports[folder] = json_record(folder, name, pin)
        stable.append(record)
    plan = reports[PLAN]
    if plan["nativeAdmissionRequested"] or reports[CRITERIA]["nativeAcceptanceLimitsApproved"]:
        raise ValueError("Unexpected authority in study evidence")
    if reports[PROBE]["planPin"] != stable[4]["sha256"] or reports[MATCH]["planPin"] != stable[4]["sha256"]:
        raise ValueError("Gaia plan identities differ")
    r4 = [file_record(REGISTRY, name, pin) for name, pin in EXPECTED_R4.items()]
    app = [file_record(APP, name, pin) for name, pin in EXPECTED_APP.items()]
    plan_assets = [file_record(STORE, entry["path"], entry["sha256"], entry.get("byteLength"))
                   for entry in plan["inputs"].values()]
    small_code = {
        f"{CONES}/verifica.py": reports[MATCH]["pinnedVerifier"],
        f"{PROBE}/sonda-gaia.js": reports[PROBE]["probeSha256"],
        f"{PROBE}/collauda.cjs": None,
        f"{MATCH}/verifica.py": None,
        f"{CRITERIA}/verifica.py": None,
        f"{BINDING}/verifica.py": None,
        f"{PLAN}/verifica.py": None,
    }
    methods = [file_record(STORE, name, pin) for name, pin in small_code.items()]
    _, archived = json_record(PLAN, "riscontro.json",
                              "bf752ae3a0e0cba3bbf54767dbd0fe23b103edfaf1b7dbd6aa5ebae6dc794ca6")
    if archived["draftSha256"] != stable[0]["sha256"]:
        raise ValueError("FITS receipt plan differs")
    fits = []
    for field in ("Orion", "M20"):
        for role, suffix in (("science", "sci"), ("mask", "dq")):
            pin = archived["fields"][field]["input"][role]
            fits.append(file_record(STORE, f"BKL046-MARS-ZTF-coppia-continua-v1-input/{field}-{suffix}.fits",
                                    pin["sha256"], pin["byteLength"]))
    catalog = []
    for pin in reports[GAIA]["verifiedSmallSet"]:
        catalog.append(file_record(STORE, "Gaia-DR3-SP-PixInsight-small-1.0.0/"+pin["name"],
                                   pin["sha256"], pin["byteLength"]))
    if len(catalog) != 4 or sum(file["byteLength"] for file in catalog) != 11931608848:
        raise ValueError("Gaia reference set differs")
    subject = {
        "schema": "BKL046_MARS_ZTF_SCIENCE_REVIEW_SUBJECT_V1",
        "scope": "UNSIGNED_REVIEW_INPUTS_AND_PROBES_NO_LAUNCHER",
        "operationFamily": "BKL046_MARS_ZTF_ORION_M20_PAIR_SPFC_MGC",
        "stageOrder": [entry["stage"] for entry in plan["steps"]],
        "runtimePins": app, "currentPolicyPins": r4, "archiveEvidence": stable, "studyMethods": methods,
        "planInputs": plan_assets, "ztfFrames": fits, "gaiaSpectraFiles": catalog,
        "runtimeBuildEvidence": "The executable hash is pinned. Windows file version alone does not establish sub-build.",
        "pending": ["Resolve prior held reservation through reviewed R4 recovery.",
                    "Qualify v13 UI separately and bind a scientific launcher, numeric acceptance limits and signed reviews.",
                    "Prove native loaded Gaia spectra, effective filter and QE, and same-stage pixel custody.",
                    "Retain M20 diagnostic, original process exit and R4 release before scientific interpretation."],
        "nativeLaunchAuthority": False, "nativeAdmissionRequested": False, "scientificClosures": 0
    }
    data = encode(subject)
    pins = sorted(stable + methods, key=lambda row: row["path"])
    with (OUTPUT/"soggetto.json").open("xb") as out:
        out.write(data)
    recovery = OUTPUT/"materiale-revisione.zip"
    with ZipFile(recovery, "x") as archive:
        archive.writestr(ZipInfo("soggetto.json"), data)
        for pin in pins:
            raw = (STORE/pin["path"]).read_bytes()
            if len(raw) != pin["byteLength"] or sha256(raw).hexdigest() != pin["sha256"]:
                raise ValueError("Review archive source changed")
            archive.writestr(ZipInfo(pin["path"]), raw)
    with ZipFile(recovery) as archive:
        if archive.testzip() is not None or archive.read("soggetto.json") != data:
            raise ValueError("Archive readback differs")
        for pin in pins:
            if sha256(archive.read(pin["path"])).hexdigest() != pin["sha256"]:
                raise ValueError("Archive entry readback differs")
    with recovery.open("rb") as archive:
        recovery_hash = file_digest(archive, "sha256").hexdigest()
    print(encode(dict(subjectSha256=sha256(data).hexdigest(), archiveSha256=recovery_hash,
                      filesInReviewArchive=len(pins)+1, verifiedExternalFiles=len(fits)+len(catalog)+len(plan_assets),
                      verifiedExternalBytes=sum(p["byteLength"] for p in fits+catalog+plan_assets),
                      verifiedRuntimeAndR4Files=len(app)+len(r4))).decode("ascii").strip())


if __name__ == "__main__":
    main()