"""Exercise the candidate with real files and retained handles on DSG-Shared."""
from hashlib import sha256
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
from uuid import uuid4

HERE = Path(__file__).parent
LOCK_SOURCE = Path("O:/BKL046-MARS-DECam-Gaia-custodia-v1/custodia_gaia.py")
LOCK_PIN = "8af29ef24395b2a8c3d053a9000eb4d4a4a86425ff953c50e9bce74f3ea1797d"
CANDIDATE_PIN = "d4e34a1738a99cd7859d3da291a59237e736de6fbd79edf28e02df985446b8ea"
PACKAGE = Path("O:/BKL051-F06-bootstrap-compose-v1/package")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def pinned(path, pin):
    raw = path.read_bytes()
    require(sha256(raw).hexdigest() == pin, "Fixture code changed")
    return runpy.run_path(str(path))


def main():
    require(os.environ["COMPUTERNAME"].upper() == "DSG-SHARED", "Wrong host")
    custody = pinned(HERE / "custodia_ztf.py", CANDIDATE_PIN)
    safe, api = pinned(LOCK_SOURCE, LOCK_PIN)["load_windows_io"](PACKAGE)
    passed = []

    def reject(expected, job):
        try:
            job()
        except ValueError as exc:
            require(str(exc) == expected, str(exc))
        else:
            raise ValueError("Unexpected success: " + expected)

    with tempfile.TemporaryDirectory(prefix="replica-", dir=HERE) as scratch:
        reservation = str(uuid4())
        root = Path(scratch) / reservation
        root.mkdir()
        binding = dict(operation="BKL046_MARS_ZTF_ORION_M20_PAIR_SPFC_MGC", reservation=reservation,
                       session=1, request="NTFS-fixture")
        fields = {"Orion": "orion-fixture", "M20": "m20-fixture"}
        slots = {key: {**binding, "invocation": invocation, "field": key} for key, invocation in fields.items()}
        content = b"fixture image bytes"
        size = len(content)
        pin = sha256(content).hexdigest()
        paths = {
            ("Orion", "calibratedImage"): root / "stage-1-calibrated.xisf",
            ("M20", "calibratedImage"): root / "stage-2-calibrated.xisf",
            ("M20", "afterSnapshot"): root / "stage-2-after.xisf",
            ("M20", "model"): root / "stage-2-model.xisf",
        }
        for path in paths.values():
            path.write_bytes(content)
        expected = {key: custody["identity"](path) for key, path in paths.items()}
        bad_model_pin = "0" * 64
        witness = subprocess.Popen([sys.executable, "-I", "-S", "-B", "-c", "import sys; sys.stdin.buffer.read(1)"],
                                   stdin=subprocess.PIPE, creationflags=subprocess.CREATE_NO_WINDOW)
        owner = custody["HeldArtifacts"](root, scope=binding, invocations=fields, safe_path=safe, api=api,
                                         assert_live=lambda _: witness.poll() is None,
                                         attested_identity=lambda slot, name, *_: expected[slot["field"], name])
        orion, m20 = slots["Orion"], slots["M20"]
        after = paths["M20", "afterSnapshot"]
        after.unlink()
        twin = root / "hardlink-fixture.xisf"
        twin.write_bytes(content)
        os.link(twin, after)
        try:
            require(after.samefile(twin), "Fixture aliases differ")
            reject("ZTF_ARTIFACT_PIN_NOT_VERIFIED", lambda: owner.stage_pin(orion, "calibratedImage"))
            passed.append("pinBeforeReadRejected")
            proof = owner.verify_before_mgc(orion, size, pin,
                                           lambda slot, data: {"field": slot["field"], "xisfSha256": sha256(data).hexdigest()})
            require(proof["xisfSha256"] == pin, "Proof mismatch")
            initial = owner.stage_pin(orion, "calibratedImage")
            require(owner.read(orion, "calibratedImage", size, pin) == content, "Final baseline bytes differ")
            require(owner.stage_pin(orion, "calibratedImage") == initial, "Retained identity drift")
            passed.append("preMgcAndFinalPinsIdentical")
            reject("DECAM_ARTIFACT_SCOPE", lambda: owner.stage_pin({**orion, "request": "different"}, "calibratedImage"))
            passed.append("foreignRequestRejected")
            reject("DECAM_ARTIFACT_READBACK", lambda: owner.read(m20, "model", size, bad_model_pin))
            reject("ZTF_ARTIFACT_PIN_NOT_VERIFIED", lambda: owner.stage_pin(m20, "model"))
            passed.append("badDigestCannotMintPin")
            require(owner.read(m20, "calibratedImage", size, pin) == content, "Unexpected bytes")
            other = owner.stage_pin(m20, "calibratedImage")
            require(other["sha256"] == initial["sha256"] and other["objectId"] != initial["objectId"],
                    "Copies with same bytes should have distinct IDs")
            passed.append("distinctSameByteCopies")
            reject("DECAM_ARTIFACT_FILE_IDENTITY", lambda: owner.read(m20, "afterSnapshot", size, pin))
            passed.append("actualHardLinkRejected")
            try:
                paths["Orion", "calibratedImage"].rename(root / "replacement.xisf")
            except OSError as exc:
                require(exc.winerror in (5, 32), "Unexpected rename error")
            else:
                raise ValueError("Held leaf unexpectedly renamed")
            passed.append("heldRenameDenied")
            reject("DECAM_ARTIFACT_EXIT_UNPROVEN", lambda: owner.release_original(lambda _: witness.poll() == 0))
            passed.append("releaseWhileWitnessLiveRejected")
        finally:
            witness.stdin.close()
            witness.wait(timeout=10)
            owner.release_original(lambda actual: actual == binding and witness.returncode == 0)
        reject("DECAM_ARTIFACT_SCOPE", lambda: owner.stage_pin(orion, "calibratedImage"))
        passed.append("pinAfterReleaseRejected")
    print(json.dumps({"schema": "BKL046_ZTF_NTFS_ARTIFACT_PIN_FIXTURE_V1", "host": "DSG-SHARED",
                      "candidateSha256": CANDIDATE_PIN, "lockModuleSha256": LOCK_PIN,
                      "passed": passed, "realFileHandles": True, "realHardLink": True,
                      "admissionSimulated": True, "realR4Calls": 0, "pixInsightStarted": False,
                      "scientificClosures": 0}, indent=2))


if __name__ == "__main__":
    main()
