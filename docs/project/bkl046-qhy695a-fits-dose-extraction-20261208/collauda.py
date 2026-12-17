"""Check FITS extraction on synthetic camera captures and pinned ASI archive frames."""
from copy import deepcopy
from datetime import datetime, timedelta, timezone
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import zipfile

ROOT = Path(__file__).parent
PLAN = ROOT.parent / "BKL046-QHY695A-Protocollo-Dose-20261208"


def module(name, file):
    spec = importlib.util.spec_from_file_location(name, file)
    value = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(value)
    return value


reader = module("dose_extract", ROOT / "estrai.py")
analyzer = module("dose_analyze", PLAN / "verifica.py")


def pin(raw):
    return sha256(raw).hexdigest()


def put(path, value):
    raw = (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()
    path.write_bytes(raw)
    return {"file": path.name, "sha256": pin(raw)}


def sample_config(instrument):
    return dict(instrument=instrument, imageTypes=dict(flat=["Flat"], dark=["Dark", "Bias"]),
                fixedHeaderValues={"XBINNING": 1, "YBINNING": 1, "GAIN": 100, "OFFSET": 50},
                temperatureC=-10, temperatureToleranceC=0.25, fitsNaiveTimescale="UTC",
                rectangleXYWH=[10, 10, 8, 8], clipBoundsDn=[0, 65535], usableSignalSpanDn=54000,
                monitorWindowToleranceSeconds=0.04)


def synthetic(root, plan):
    import numpy as np
    from astropy.io import fits

    spec = dict(schema="BKL046_CAMERA_FITS_DOSE_INPUT_V1", pairs=[])
    spec["configuration"] = put(root / "configuration.json", sample_config("QHY695A synthetic"))
    logger = dict(schema="BKL046_EXPOSURE_DOSE_LOG_V1", referenceId="synthetic-photodiode",
                  unit="arbitrary-integrated-dose", rows=[])
    counter = 0
    stamp = datetime(2026, 12, 8, tzinfo=timezone.utc)
    pattern = (np.indices((32, 32)).sum(axis=0) % 2).astype(int) * 2 - 1
    for session in range(plan["requiredIndependentSessions"]):
        for level in plan["targetFractionsOfUsableSignal"]:
            duration = 10 * level
            dose = duration
            for pair in range(plan["matchedPairsPerLevelPerSession"]):
                record = dict(session=f"synthetic-{session}", level=level, pair=pair)
                for role in ("flat", "dark"):
                    items = []
                    for sign in (-1, 1):
                        start = stamp + timedelta(days=session, seconds=counter * 10)
                        center = 80 + (round(5000 * dose) if role == "flat" else 0)
                        pixels = (center + sign * (2 if role == "dark" else 15) * pattern).astype(np.uint16)
                        hdu = fits.PrimaryHDU(pixels)
                        hdu.header.update({"INSTRUME": "QHY695A synthetic", "IMAGETYP": role.capitalize(),
                                           "DATE-OBS": start.isoformat(), "TIMESYS": "UTC", "EXPTIME": duration,
                                           "XBINNING": 1, "YBINNING": 1, "GAIN": 100, "OFFSET": 50,
                                           "CCD-TEMP": -10.0})
                        file = root / f"capture-{counter:04d}.fits"
                        hdu.writeto(file, checksum=True)
                        raw = file.read_bytes()
                        frame = dict(file=file.name, sha256=pin(raw))
                        items.append(frame)
                        if role == "flat":
                            logger["rows"].append(dict(flatSha256=frame["sha256"], startUtc=start.isoformat(),
                                endUtc=(start + timedelta(seconds=duration)).isoformat(), integratedDose=dose))
                        counter += 1
                    record[role] = items
                spec["pairs"].append(record)
    spec["monitor"] = put(root / "monitor.json", logger)
    put(root / "manifest.json", spec)
    extracted = reader.extract(root)
    result = analyzer.analyze(plan, extracted)
    assert result["status"] == "DESCRIPTIVE_RESULTS" and len(result["responseFolds"]) == 42
    first = extracted["rows"][0]
    assert first["flatCenteredDifferenceVarianceDn2"] == 900.0 and first["darkCenteredDifferenceVarianceDn2"] == 16.0
    assert abs(first["flatMeanDn"] - first["darkMeanDn"] - 2500) < 1e-10
    assert all(abs(row["acrossSessions"]["signedResidualDn"]) < 1e-8 for row in result["responseFolds"])

    bad = deepcopy(logger)
    bad["rows"][0]["endUtc"] = (datetime.fromisoformat(bad["rows"][0]["endUtc"]) + timedelta(seconds=1)).isoformat()
    spec["monitor"] = put(root / "bad-monitor.json", bad)
    put(root / "manifest.json", spec)
    try:
        reader.extract(root)
    except ValueError as exc:
        assert str(exc) == "MONITOR_WINDOW_MISMATCH"
    else:
        raise AssertionError("Wrong monitor window accepted")
    spec["monitor"] = {"file": "monitor.json", "sha256": pin((root / "monitor.json").read_bytes())}
    put(root / "manifest.json", spec)
    target = root / spec["pairs"][0]["flat"][0]["file"]
    with target.open("ab") as file:
        file.write(b"\x00")
    try:
        reader.extract(root)
    except ValueError as exc:
        assert str(exc) == "SOURCE_PIN"
    else:
        raise AssertionError("Modified FITS accepted")
    return dict(syntheticFITS=counter, flatDarkPairs=len(extracted["rows"]), heldDoseFolds=len(result["responseFolds"]),
                monitorWindowMismatchRefused=True, modifiedFitsRefused=True, cameraQualified=False)


def historical(archive_root, receipt_path):
    raw = receipt_path.read_bytes()
    assert pin(raw) == "65f914e2830af1c9152322c80970461c72bba7e9fdd9fe86f44b3069f9e8b5bc"
    receipt = json.loads(raw)["sourceMembers"]
    fields = sample_config("ZWO ASI2600MC Pro")
    fields["rectangleXYWH"] = [704, 544, 128, 128]
    samples = {}
    for typ, name, key in (("flat", "Flats_3s.zip", "flat"), ("dark", "Offsets_3s.zip", "shortDark")):
        frames = []
        with zipfile.ZipFile(archive_root / name) as archive:
            for entry in receipt[key][:2]:
                content = archive.read(entry["file"])
                assert pin(content) == entry["sha256"]
                pixels, start, duration = reader.decode_frame(content, fields, typ)
                assert start.isoformat(timespec="milliseconds").split("+")[0] == entry["date"] and duration == 3
                frames.append(pixels)
        samples[typ] = reader.mean_pair(frames)
    return dict(archiveInstrument=fields["instrument"], exactFrames=4, roi=fields["rectangleXYWH"],
                measurements=samples, independentMonitorPresent=False, physicalLinearityQualified=False)


def main(runtime, archives, receipt, output):
    sys.path.insert(0, str(runtime))
    plan, plan_pin = analyzer.load(PLAN / "protocollo.json")
    assert plan_pin == analyzer.PLAN_SHA256
    with TemporaryDirectory(prefix="QHY-FITS-fixture-") as directory:
        sim = synthetic(Path(directory), plan)
    actual = historical(archives, receipt)
    report = dict(schema="BKL046_QHY695A_FITS_DOSE_EXTRACTION_VALIDATION_V1", synthetic=sim,
                  archivalControl=actual, nativeExecutions=0, scientificClosures=0)
    with output.open("x", encoding="utf-8", newline="\n") as result:
        json.dump(report, result, sort_keys=True, indent=2, allow_nan=False)
        result.write("\n")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))