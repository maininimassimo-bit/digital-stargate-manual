"""Verify and load the review capsule from a clean directory."""

import json
from hashlib import sha256
from pathlib import Path, PurePosixPath
import runpy
import subprocess
from tempfile import TemporaryDirectory
from zipfile import ZipFile


ROOT = Path(__file__).resolve().parent
API = runpy.run_path(str(ROOT / "pacchetto.py"))
MANIFEST_SHA = "6173a9944751683de2ef998776699a90a4654c2ec6657bc0647aa557b60f48ec"
ARCHIVE_SHA = "027a9e17c89645dbf3b705b222bc5e0e095d83385903a254b7d97ce34b7faa8b"
NODE = Path("C:/Program Files/DSG-MARS-v12-Signer/node.exe")
KEYS = ("trustRaw", "subjectRaw", "arbRaw", "rqRaw", "enrollmentRaw", "ownerRaw")


def digest(raw):
    return sha256(raw).hexdigest()


def refuse(attempt, expected):
    try:
        attempt()
    except ValueError as error:
        assert str(error) == expected, str(error)
    else:
        raise AssertionError(expected)


def unpack(output):
    manifest_raw = (ROOT / "manifest-runtime.json").read_bytes()
    assert digest(manifest_raw) == MANIFEST_SHA
    manifest = json.loads(manifest_raw)
    assert manifest["entry"] == API["ENTRY"] and manifest["deploymentAuthorized"] is False
    archive_path = ROOT / "runtime.zip"
    assert digest(archive_path.read_bytes()) == ARCHIVE_SHA
    files = {row["runtimePath"]: row for row in manifest["files"]}
    assert len(files) == len(manifest["files"])
    with ZipFile(archive_path) as archive:
        assert sorted(archive.namelist()) == sorted(["manifest.json", *files])
        assert archive.read("manifest.json") == manifest_raw
        (output / "manifest.json").write_bytes(manifest_raw)
        for key, row in files.items():
            path = PurePosixPath(key)
            assert not path.is_absolute() and ".." not in path.parts and len(path.parts) == 2
            assert all("\\" not in part and ":" not in part for part in path.parts)
            info = archive.getinfo(key)
            limit = 262144 if key == API["PARENT"] + "/launcher-sorgenti.zip" else 65536
            assert info.file_size == row["size"] and 0 < info.file_size <= limit
            source = archive.read(key)
            assert digest(source) == row["sha256"]
            destination = output.joinpath(*path.parts)
            destination.parent.mkdir(exist_ok=True)
            with destination.open("xb") as file:
                file.write(source)
    return manifest


def check_runtime(output, manifest):
    companion = output / API["PARENT"]
    assert digest((companion / "manifest-candidato.json").read_bytes()) == API["PARENT_SHA"]
    assert digest((companion / "launcher-sorgenti.zip").read_bytes()) == manifest["nativeParentArchive"]["sha256"]
    entry = runpy.run_path(str(output / manifest["entry"]))
    scope = dict(configuration={}, observer={}, usage=dict.fromkeys(
        ("enrolled", "enrolled_id", "actions", "actions_id")), acquisition_sha256="", fd3={},
        caller_pid=0, caller_filetime="", image_path_sha256="b" * 64, bridge={}, operator_sid="",
        scope={}, enrollment_nonce="", expires_ms=0, ready=None, confirmed=None)
    refuse(lambda: entry["serve"](**scope), "DECAM_OPERATOR_TOKEN_SCOPE")

    channel_dir = output / "BKL046-MARS-DECam-Canale-Firmatario-V4-20261210"
    channel = runpy.run_path(str(channel_dir / "collega.py"))
    chain = dict.fromkeys(KEYS, "eA==")
    chain["preparedScope"] = dict.fromkeys(entry["SCOPE_FIELDS"], "fixture")
    accesses = []

    def service():
        accesses.append("service")
        return True

    callbacks = {**{key: (lambda *args, lookup=key: accesses.append(lookup))
                     for key in channel["LOOKUPS"] - {"service"}}, "service": service}
    config = {"chain": chain, "root": str(output), "trustObservation": {"status": "ATTESTED"}}

    def launch():
        with channel["worker_at"](entry["WORKER"], entry["WORKER_SHA"], config, callbacks):
            raise AssertionError("Unexpected ordinary worker readiness")

    refuse(launch, "DECAM_SIGNER_FRAME_OR_EOF")
    assert accesses == ["service"]
    relay = runpy.run_path(str(output / "BKL046-MARS-DECam-Canale-Osservatore-Operativo-V4-20261210/relay.py"))
    assert "request_observation" in relay["transport"]()
    reader = runpy.run_path(str(output / "BKL046-MARS-DECam-Lettore-Prova-Grafica-V4-20261210/lettore.py"))
    rt = reader["load"](reader["READER"], reader["READER_SHA"])
    assert len(rt["installed_material"]()) == 3

    observer = output / "BKL046-MARS-DECam-Fiducia-Osservatore-V4-20261210/collega.cjs"
    process = subprocess.run([NODE, "-e", "process.stdout.write(require(process.argv[1]).inspectObserverFiles(process.argv[2]))",
                              observer, output], check=True, capture_output=True, timeout=10)
    assert set(json.loads(process.stdout)) == {"broker", "channel", "proof", "win32"}
    close = runpy.run_path(str(output / "BKL046-MARS-DECam-Lettore-Chiusura-Operativo-V4-20261210/chiusura.py"))
    assert close["read_code"](close["PROPOSAL"], close["PROPOSAL_SHA"])
    consumed = output / "BKL046-MARS-DECam-Consumo-Operativo-V4-20261210/consumo.py"
    assert consumed.is_file()
    consumed.write_bytes(consumed.read_bytes() + b"\n")
    refuse(lambda: entry["serve"](**scope), "DECAM_START_INGRESS_DEPENDENCY")
    return digest(process.stdout)


def main():
    with TemporaryDirectory(prefix="decam-v4-runtime-") as work:
        scratch = Path(work)
        manifest = unpack(scratch)
        observer_manifest_sha = check_runtime(scratch, manifest)
    print(json.dumps({"runtimeFilesVerified": len(manifest["files"]),
                      "externalFilesRecorded": len(manifest["externalFiles"]),
                      "archiveSha256": ARCHIVE_SHA, "isolatedRuntimeLoaded": True, "scientificParentMatched": True,
                      "observedObserverManifestSha256": observer_manifest_sha,
                      "tamperedModuleRejected": True, "deployedServiceTokenObserved": False,
                      "canonicalAdmissionRequested": False, "pixInsightStarted": False}, indent=2))


if __name__ == "__main__":
    main()
