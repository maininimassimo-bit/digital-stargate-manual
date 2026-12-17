"""Compare the previous and corrected readers on the same single-camera FITS fixtures."""
from datetime import datetime, timedelta, timezone
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
ORIGINAL = "767c14dbdedb92e9230b48d2aba42541f0b880645b7f60f52d2263df85efda97"


def module(name, file):
    spec = importlib.util.spec_from_file_location(name, file)
    value = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(value)
    return value


def store(path, body):
    path.write_text(json.dumps(body, sort_keys=True), encoding="utf-8")
    return {"file": path.name, "sha256": sha256(path.read_bytes()).hexdigest()}


def build(root, overlap, missing, reversed_manifest):
    import numpy as np
    from astropy.io import fits

    root.mkdir()
    cfg = store(root / "config.json", {
        "instrument": "synthetic single QHY", "imageTypes": {"flat": ["Flat"], "dark": ["Dark"]},
        "fixedHeaderValues": {"XBINNING": 1}, "temperatureC": -10, "temperatureToleranceC": 0.1,
        "rectangleXYWH": [0, 0, 4, 4], "clipBoundsDn": [0, 65535], "usableSignalSpanDn": 60000,
        "monitorWindowToleranceSeconds": 0.01,
    })
    base = datetime(2026, 12, 8, tzinfo=timezone.utc)
    captures = [{"flat": (0, 1), "dark": (2, 3)}, {"flat": (4, 5), "dark": (6, 7)}]
    if overlap == "crossSessionFlatDark":
        captures[1]["flat"] = (2.5, 5)
    elif overlap == "crossPairDarkDark":
        captures[1]["dark"] = (2.5, 7)
    elif overlap == "flatFlat":
        captures[1]["flat"] = (0, 5)

    pairs, doses = [], []
    for index, capture in enumerate(captures):
        session = "B" if index == 1 and overlap == "crossSessionFlatDark" else "A"
        pair = {"session": session, "level": 0.1, "pair": index, "flat": [], "dark": []}
        for role, starts in capture.items():
            for frame, stamp in enumerate(starts):
                path = root / f"{index}-{role}-{frame}.fits"
                time = base + timedelta(seconds=stamp)
                hdu = fits.PrimaryHDU(np.arange(16, dtype=np.uint16).reshape(4, 4) + 32 + index)
                hdu.header.update({"INSTRUME": "synthetic single QHY", "IMAGETYP": role.capitalize(),
                                   "XBINNING": 1, "CCD-TEMP": -10, "TIMESYS": "UTC",
                                   "DATE-OBS": time.isoformat(), "EXPTIME": 1})
                hdu.writeto(path, checksum=True)
                pin = sha256(path.read_bytes()).hexdigest()
                pair[role].append({"file": path.name, "sha256": pin})
                if role == "flat" and (not missing or index != 1 or frame != 1):
                    doses.append({"flatSha256": pin, "startUtc": time.isoformat(),
                                  "endUtc": (time + timedelta(seconds=1)).isoformat(),
                                  "integratedDose": 5})
        pairs.append(pair)
    if reversed_manifest:
        pairs.reverse()
    log = store(root / "monitor.json", {"schema": "BKL046_EXPOSURE_DOSE_LOG_V1",
                "referenceId": "fixture", "unit": "fixture-dose", "rows": doses})
    store(root / "manifest.json", {"schema": "BKL046_CAMERA_FITS_DOSE_INPUT_V1",
          "configuration": cfg, "monitor": log, "pairs": pairs})


def run(runtime, scratch, output):
    sys.path.insert(0, str(runtime))
    original = ROOT / "fonti" / "estrai-v1.py"
    assert sha256(original.read_bytes()).hexdigest() == ORIGINAL
    old = module("old_reader", original)
    new = module("updated_reader", ROOT / "estrai.py")
    cases = (
        ("touchingIntervals", None, False, False),
        ("manifestReverseOrder", None, False, True),
        ("missingMonitorRetained", None, True, False),
        ("acrossSessions", "crossSessionFlatDark", False, False),
        ("betweenDarkPairs", "crossPairDarkDark", False, False),
        ("simultaneousFlats", "flatFlat", False, False),
    )
    outcomes = {}
    with tempfile.TemporaryDirectory(dir=scratch, prefix="qhy-clock-") as work:
        for name, overlap, missing, reverse in cases:
            root = Path(work) / name
            build(root, overlap, missing, reverse)
            baseline = old.extract(root)
            assert len(baseline["rows"]) == 2
            if overlap:
                try:
                    new.extract(root)
                except ValueError as exc:
                    assert str(exc) == "CAMERA_EXPOSURE_OVERLAP"
                else:
                    raise AssertionError(name)
                outcomes[name] = "PREVIOUSLY_ACCEPTED_NOW_REFUSED"
            else:
                assert new.extract(root) == baseline
                if missing:
                    assert baseline["rows"][1]["monitorSynchronized"] is False
                    assert baseline["rows"][1]["pairedMonitorDose"] is None
                outcomes[name] = "EXACT_RESULT_PRESERVED"
    report = {"schema": "BKL046_QHY695A_FITS_EXPOSURE_CHRONOLOGY_V1",
              "previousReaderSha256": ORIGINAL, "cases": outcomes, "nativeExecutions": 0,
              "realCameraQualified": False, "scientificClosures": 0}
    with output.open("x", encoding="utf-8", newline="\n") as file:
        json.dump(report, file, sort_keys=True, indent=2)
        file.write("\n")


if __name__ == "__main__":
    run(*(Path(x).resolve() for x in sys.argv[1:]))
