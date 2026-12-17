from hashlib import file_digest, sha256
import json
import math
from pathlib import Path
import sys

ROOT, APP, DEPS = map(Path, sys.argv[1:])
sys.path.insert(0, str(DEPS))
import numpy as np
from astropy.io import fits

SUBJECT_PIN = "4ed8b8d81306b071e700f0930575e7e0de1830f3b28c3963a3c4a3817c5a2994"
PROTOCOL_PIN = "7814303470796697113b4ea4bd1437c0171a6462eb07777daa120874a477f946"
APP_PIN = "be6aef58f85ce86cd174bf6354529fc43a63acb598aae543f5cff7541284182a"


def read(path, pin):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != pin:
        raise ValueError(f"Pin differs: {path.name}")
    return raw


def fits_payload(entry):
    path = ROOT/entry["path"]
    with path.open("rb") as stream:
        if path.stat().st_size != entry["byteLength"] or file_digest(stream, "sha256").hexdigest() != entry["sha256"]:
            raise ValueError("FITS differs from subject")
        stream.seek(0)
        data = fits.getdata(stream, ext=0, memmap=False)
    if data.shape != (3080, 3072):
        raise ValueError("FITS shape differs")
    return data


def interval(values):
    return [float(values.min()), float(values.max())]


def summary_clip(values):
    low, high = int(np.count_nonzero(values < 0)), int(np.count_nonzero(values > 1))
    return {"belowZero": low, "aboveOne": high, "wouldClip": low+high}


def exercise(raw, dq, gain, zero):
    if not np.isfinite(raw).all():
        raise ValueError("Nonfinite FITS values")
    covered = dq == 0
    values = raw[covered].astype(np.float64)
    encoded = ((values-zero)/gain).astype(np.float32)
    post_encode = ((encoded.astype(np.float64)*gain)+zero)
    border = len(values)-int(np.count_nonzero((encoded > 0) & (encoded < 1)))
    numeric = {
        "coveredSamples": int(values.size),
        "excludedByDq": int(raw.size-values.size),
        "rawZeroOnCovered": int(np.count_nonzero(values == 0)),
        "rawDnRange": interval(values),
        "rawUsedDirectly": summary_clip(values[values != 0]),
        "encodingRange": interval(encoded),
        "encodedSamplesAtOrOutsideBoundaries": border,
        "roundtripMaxAbsoluteDn": float(abs(post_encode-values).max()),
        "headroomDnLowHigh": [float(values.min()-zero), float(zero+gain-values.max())],
    }
    if border or values.size == 0:
        raise ValueError("Encoding does not contain all covered values")
    # Pure external model fixtures, with a sign change and a smooth 2-D shape.
    # This computes the upper middle model value, not interpolation between two ranks.
    y, x = np.indices(raw.shape, sparse=True, dtype=np.float64)
    profile = (np.sin(x*2*np.pi/512) + np.cos(y*2*np.pi/768))/2
    sampling_step = max(1, math.floor(math.sqrt(raw.size/4e6)))
    if sampling_step != 1:
        raise ValueError("Sampling step differs from the frozen geometry")
    cases = {}
    for amplitude in (64, 512, 131072):
        model = (profile*amplitude)[covered]
        middle = len(model)//2
        median = float(np.partition(model, middle)[middle])
        expected = values-model+median
        signed_model_in_encoded_units = model/gain
        corrected = encoded.astype(np.float64)-signed_model_in_encoded_units+median/gain
        clipping = summary_clip(corrected)
        out = np.clip(corrected, 0, 1).astype(np.float32).astype(np.float64)*gain+zero
        kept = (corrected >= 0) & (corrected <= 1)
        if amplitude in (64,512) and clipping["wouldClip"] != 0:
            raise ValueError("Unexpected clipping in mild synthetic gradient")
        if amplitude == 131072 and clipping["wouldClip"] == 0:
            raise ValueError("Extreme negative control did not detect clipping")
        cases[str(amplitude)] = {
            "fixtureMedianDn": median, "outputUnclippedRangeDn": interval(expected),
            "clipCheck": clipping, "preservedUncoveredSentinelCount": int(raw.size-values.size),
            "insideDomainMaxAbsoluteErrorDn": float(abs(out[kept]-expected[kept]).max()),
        }
    numeric.update(samplingStep=sampling_step, fixtureModelAmplitudesDn=cases)
    return numeric


def main():
    subject = json.loads(read(ROOT/"BKL046-MARS-ZTF-soggetto-scientifico-20261204/soggetto.json", SUBJECT_PIN))
    mapping = json.loads(read(ROOT/"BKL046-MARS-ZTF-oracolo-post-SPFC-20261203/protocollo.json", PROTOCOL_PIN))
    source = read(APP/"src/scripts/AstrometricRegistration/AstrometricRegistrationEngine.js", APP_PIN).decode("utf-8-sig")
    for expression in ("if ( t[k] != 0 )", "t[k] - g[k] + median", "(v > 1) ? 1 : v"):
        if expression not in source:
            raise ValueError("Installed model application semantics differ")
    gain, zero = mapping["encodingGainDn"], mapping["encodingZeroDn"]
    by_field = {}
    for field in ("Orion", "M20"):
        sci, = [pin for pin in subject["ztfFrames"] if pin["path"].endswith(field+"-sci.fits")]
        dq, = [pin for pin in subject["ztfFrames"] if pin["path"].endswith(field+"-dq.fits")]
        by_field[field] = exercise(fits_payload(sci), fits_payload(dq), gain, zero)
    return {
        "schema": "BKL046_MARS_MGC_DN_MAPPING_STUDY_V1",
        "sourcePins": {"subject": SUBJECT_PIN, "numericProtocol": PROTOCOL_PIN, "installedWrapper": APP_PIN},
        "numpyVersion": np.__version__, "gainDn": gain, "dnAtEncodedZero": zero,
        "fields": by_field, "coverageRule": "RAW_DQ_ZERO_FOR_THIS_OFFLINE_EXERCISE",
        "nativePreflightMustRecompute": ["Same-stage mapping", "actual zero-sentinel policy",
                                         "signed model units and mask", "actual clipping count"],
        "pixInsightNativeExecuted": False, "admissionRequested": False, "scientificClosures": 0,
    }


print(json.dumps(main(), sort_keys=True, indent=2, allow_nan=False))