"""Build and verify a review-only bootstrap capsule; no installation entry point."""
from hashlib import file_digest, sha256
import json
from pathlib import Path, PurePosixPath
import stat
import sys
from uuid import uuid4
import zipfile


HERE = Path(__file__).parent
ROOT = HERE.parent
COMMISSION = ROOT / "BKL046-MARS-PJSR-commissioning-v375"
ARCHIVE = Path("U:/coordinatore-r4-bkl046/BKL046-MARS-PJSR-SCM-pacchetto-v427.zip")
CONTROL = Path("C:/Program Files/DSG-MARS-PJSR-1719-Control")
STATE = Path("K:/DigitalStarGate/pixinsight-coordination-20261114-r1/state")
RESERVATION = "4cbfc473-7bd6-4314-a58c-92728127a9e8"
ACTIVE = "8928901db1f608b24d46a610f5707625073d586c0977b2129ccfc5321fe64a5a"
ORIGINAL = "a716bdb51c7778d0f0da27c00de5b9d12f0892ebe58e96cb3e8bb4410b02eaf7"
SOURCE = "d5081a2b1cc466dac0b5333b7f9923d945f3e42947f97964ef30164e2ace9146"
FIXTURE = "e0e69c3a0ac5a3c332d9e98b7e582bb82b1ec79f26db98e780872f2238d2895c"
SID = "S-1-5-80-623455025-3015614041-2324537614-2483259741-915180139"
CHANGES = {
    "service/r4_originals.py": ("BKL046-MARS-PJSR-SCM-originali-v419/r4_originals.py",
                                 "d533ff794a6bd0e41b66ad0f05842c5c32923a168aa4598d734401c1b6fe486d"),
    "service/ricevuta.py": ("BKL046-MARS-PJSR-SCM-ricevuta-v420/ricevuta.py",
                            "6cd9ff98fb5abd59d3d83ed0ea502229af7d6f381c851f734388d8450bf095f5"),

    "service/workload.py": ("BKL046-MARS-PJSR-SCM-ricevuta-v420/workload.py",
                            "9456159f58f8983400074cab6ed22ab8c1e72b740336a9b21784fa4f731ff315"),
    "service/bootstrap.cjs": ("BKL046-MARS-PJSR-chiave-iniziale-v414/bootstrap.cjs",
                              "b5502e9b3506488ed86812df6700b33265a2ff57b42b28365e0895be5860cd05"),
    "service/pubblica-esclusivo.py": ("BKL046-MARS-PJSR-chiave-iniziale-v414/pubblica-esclusivo.py",
                                      "30c51890429b88366d4931ba78a568e14f4afbf6d4b13a2941e862312f74cf3b"),
}


def digest(raw):
    return sha256(raw).hexdigest()


def encode(row):
    return (json.dumps(row, indent=2, sort_keys=True, allow_nan=False) + "\n").encode()


def file_pin(path, expected=None, length=None):
    info = path.lstat()
    assert stat.S_ISREG(info.st_mode) and info.st_nlink == 1 and not info.st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT
    assert path.resolve(strict=True) == path
    if length is not None:
        assert info.st_size == length
    with path.open("rb") as stream:
        actual = file_digest(stream, "sha256").hexdigest()
    if expected is not None:
        assert actual == expected, str(path)
    return actual


def read(path, pin):
    raw = path.read_bytes()
    assert digest(raw) == pin
    return json.loads(raw)


def save(path, raw):
    if path.exists():
        assert path.read_bytes() == raw
    else:
        with path.open("xb") as file:
            file.write(raw)


def registry():
    assert not CONTROL.exists()
    file_pin(STATE / "active.json", ACTIVE)
    file_pin(STATE / (RESERVATION + "-acquired.json"), ACTIVE)
    file_pin(STATE / (RESERVATION + "-original.json"), ORIGINAL)
    assert not (STATE / (RESERVATION + "-released.json")).exists()
    info = STATE.lstat()
    assert stat.S_ISDIR(info.st_mode) and not info.st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT
    assert STATE.resolve(strict=True) == STATE
    return ":".join(map(str, (info.st_dev, info.st_ino, info.st_birthtime_ns)))


def signed_path(name):
    candidate = PurePosixPath(name)
    assert not candidate.is_absolute() and ".." not in candidate.parts and candidate.as_posix() == name
    return candidate


def prepare(mode):
    identity = registry()
    source = read(COMMISSION / "commissioning-manifest.json", SOURCE)
    tested = read(ROOT / "BKL046-MARS-PJSR-SCM-bootstrap-v415/riscontro.json", FIXTURE)
    assert source["schema"] == "BKL046_MARS_PJSR_COMMISSIONING_PACKAGE_V1" and len(source["files"]) == 800
    assert source["serviceSid"] == SID and not tested["actualScmTokenTested"]
    assert tested["canonicalR4ReadbackSha256"] == ACTIVE
    verified = read(ROOT / "BKL046-MARS-PJSR-SCM-ricevuta-v420/riscontro.json",
                    "f3da632f96970bcd2ae559194c82d2a85123785cd6715178bcf215621bab8d5b")
    assert verified["fixtureWindowsTelemetry"] and not verified["installedServiceUsed"]
    runtime = {}
    files = []
    replaced = {"service/workload.py", "worker-config.json", "service/service-config.json"}
    for record in source["files"]:
        rel = record["path"]
        original = COMMISSION / "payload" / signed_path(rel)
        if rel in replaced:
            continue
        file_pin(original, record["sha256"], record["bytes"])
        runtime[rel] = original
        files.append(record)
    extras = {}
    for rel, (relative_path, pin) in CHANGES.items():
        path = ROOT / relative_path
        if rel in ("service/bootstrap.cjs", "service/pubblica-esclusivo.py"):
            assert tested["sources"][rel] == pin
        file_pin(path, pin)
        extras[rel] = path.read_bytes()
    boot_module = {}
    code = extras["service/ricevuta.py"]
    exec(compile(code, "receipt-telemetry", "exec"), boot_module)
    boot = boot_module["current_process"]()["bootId"]
    attempt_file = HERE / "tentativo-candidato.json"
    if mode == "build" and not attempt_file.exists():
        save(attempt_file, encode({"schema": "BKL046_BOOTSTRAP_REVIEW_ATTEMPT_V1",
                                   "bootId": boot, "attempt": uuid4().hex}))
    request = json.loads(attempt_file.read_bytes())
    assert request["schema"] == "BKL046_BOOTSTRAP_REVIEW_ATTEMPT_V1" and request["bootId"] == boot
    assert isinstance(request["attempt"], str) and len(request["attempt"]) == 32
    extras["worker-config.json"] = encode({
        "schema": "BKL046_MARS_PJSR_BOOTSTRAP_POLICY_V3", "serviceSid": SID,
        "registryDirectoryIdentity": identity, "activeSha256": ACTIVE,
        "acquiredSha256": ACTIVE, "originalSha256": ORIGINAL, "reservation": RESERVATION,
        "attempt": request["attempt"], "bootId": boot,
    })
    python = next(row for row in files if row["path"] == "runtime/python/python.exe")
    extras["service/service-config.json"] = encode({
        "schema": "BKL046_MARS_PJSR_WINDOWS_SERVICE_V1", "serviceSid": SID,
        "python": str(CONTROL / "runtime/python/python.exe"), "pythonSha256": python["sha256"],
        "workloadSha256": digest(extras["service/workload.py"]),
        "workerPolicySha256": digest(extras["worker-config.json"]),
    })
    files.extend({"path": rel, "bytes": len(raw), "sha256": digest(raw)} for rel, raw in extras.items())
    files.sort(key=lambda row: row["path"])
    assert len(files) == len({row["path"].casefold() for row in files}) == 804
    manifest = encode({
        "schema": "BKL046_MARS_PJSR_BOOTSTRAP_REVIEW_PACKAGE_V2",
        "sourceManifestSha256": SOURCE, "workloadFixtureSha256": "f3da632f96970bcd2ae559194c82d2a85123785cd6715178bcf215621bab8d5b",
        "baseAclFixtureSha256": FIXTURE, "attemptRecordSha256": file_pin(attempt_file),
        "serviceSid": SID, "serviceName": "DSGMarsPjsrIssuer", "startDuringDeployment": False,
        "targetControlPath": str(CONTROL), "output": "bootstrap-output",
        "configurationSha256": digest(extras["service/service-config.json"]), "files": files,
    })
    return identity, runtime, extras, manifest


def run(mode, destination):
    assert mode in ("build", "verify")
    identity, base, extra, manifest = prepare(mode)
    save(HERE / "manifest-candidato.json", manifest)
    if mode == "build" and not ARCHIVE.exists():
        staging = ARCHIVE.with_suffix(".partial.zip")
        with zipfile.ZipFile(staging, "x", compression=zipfile.ZIP_DEFLATED, compresslevel=4) as archive:
            for rel, path in base.items():
                archive.write(path, "payload/" + rel)
            for rel, raw in extra.items():
                archive.writestr("payload/" + rel, raw)
            archive.writestr("manifest-candidato.json", manifest)
        staging.rename(ARCHIVE)

    with zipfile.ZipFile(ARCHIVE) as archive:
        rows = json.loads(manifest)["files"]
        members = {"payload/" + row["path"] for row in rows} | {"manifest-candidato.json"}
        assert set(archive.namelist()) == members and len(archive.namelist()) == len(members)
        assert archive.read("manifest-candidato.json") == manifest
        for row in rows:
            member = "payload/" + row["path"]
            assert archive.getinfo(member).file_size == row["bytes"]
            with archive.open(member) as stream:
                assert file_digest(stream, "sha256").hexdigest() == row["sha256"], member
        public_ca = "payload/runtime/python/Lib/codex-rejected-cas.pem"
        cert = archive.read(public_ca)
        assert digest(cert) == "c916ce1b14ed8ca69e9b5c9fab22799a900dd610d6d4ec9b1347f4fd48e53718"
        assert cert.count(b"-----BEGIN TRUSTED CERTIFICATE-----") == cert.count(b"-----END TRUSTED CERTIFICATE-----") == 1
        assert b"PRIVATE KEY" not in cert
        assert {name for name in members if name.endswith((".dpapi", ".pem", ".key"))} == {public_ca}
    assert registry() == identity
    resolved_archive = ARCHIVE.resolve(strict=True)
    assert resolved_archive.name == ARCHIVE.name and resolved_archive.parent == ARCHIVE.parent.resolve(strict=True)
    summary = {"schema": "BKL046_MARS_PJSR_BOOTSTRAP_PACKAGE_RESULT_V1", "filesVerified": 804,
               "runtimeFilesVerified": sum(name.startswith("runtime/") for name in base),
               "manifestSha256": digest(manifest), "archiveSha256": file_pin(resolved_archive),
               "canonicalActiveSha256": ACTIVE, "canonicallyAdmitted": False,
               "serviceInstalled": False, "bootstrapKeyGenerated": False, "pixInsightStarted": False,
               "requiresNewInstallationReview": True, "terminalReceiptRequired": True, "r4RightsRequired": 60}
    save(Path(destination), encode(summary))
    print(json.dumps(summary), flush=True)


if __name__ == "__main__":
    run(*sys.argv[1:])
