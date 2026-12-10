from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import runpy
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from prepara import bundle, manifest_for, DEPENDENCIES


sys.path.insert(0, str(DEPENDENCIES))
fixture = runpy.run_path(str(DEPENDENCIES / "collauda.py"))
sys.path.remove(str(DEPENDENCIES))
plan = fixture["PLAN"].read_bytes()
refuse = fixture["refusal"]
start, end, camera = (fixture[key] for key in ("START", "END", "CAMERA_PIN"))


with TemporaryDirectory(prefix="qhy695a-batch-") as work:
    directory = Path(work).resolve()
    for index, seconds in enumerate((0.02, 0.15, 0.40, 0.85, 1.10, 1.30)):
        for kind in ("FLAT", "DARK"):
            signal = 500 + (round(min(seconds, 1)*60000) if kind == "FLAT" else 0)
            for seq in range(2):
                fixture["make_frame"](directory, f"{kind}-{index}-{seq}.fits", kind, seconds, signal,
                                      "2026-01-02T10:00:00.123", seq=seq)
    first = bundle(directory, plan, camera, start, end, .001)
    assert first == bundle(directory, plan, camera, start, end, .001)
    with ZipFile(BytesIO(first)) as archive:
        manifest = archive.read("manifest-pilota.json")
        report = json.loads(archive.read("riscontro-pilota.json"))
        assert report["verifiedFITS"] == 24 and report["manifestSha256"] == sha256(manifest).hexdigest()
        assert all(len(item["exposures"]) == 12 for item in report["proposals"].values())
    refuse("FITS_CAMERA_IDENTITY", lambda: bundle(directory, plan, "0"*64, start, end, .001))
    _, _, unchanged = manifest_for(directory, plan, start, end, .001)
    (directory / "DARK-0-0.fits").rename(directory / "saved.tmp")
    refuse("PILOT_BATCH_CHANGED", unchanged)
    refuse("PILOT_BATCH_MATCHED_PAIRS", lambda: bundle(directory, plan, camera, start, end, .001))
    (directory / "saved.tmp").rename(directory / "DARK-0-0.fits")
    duplicate = directory / "extra.fits"
    duplicate.write_bytes((directory / "FLAT-0-0.fits").read_bytes())
    refuse("PILOT_BATCH_MATCHED_PAIRS", lambda: bundle(directory, plan, camera, start, end, .001))
    print(json.dumps({"deterministicZip": True, "actualFitsBytes": 24, "coverageReadyReport": True,
                      "wrongCameraRejected": True, "missingOrExtraFrameRejected": True,
                      "driftRejected": True, "actualEagleFITS": False, "nativeExecutions": 0}, indent=2))
