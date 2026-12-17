from hashlib import file_digest, sha256
import json
from pathlib import Path
import sys
import tempfile

ROOT, DEPS, DEST = map(Path, sys.argv[1:])
sys.path.insert(0, str(DEPS))
import numpy as np
from astropy.io import fits
from astropy.wcs import WCS

SUBJECT_PIN = "4ed8b8d81306b071e700f0930575e7e0de1830f3b28c3963a3c4a3817c5a2994"
STUDY_PIN = "20739ecdc302743ff9db2bd12043903e7265dfc9cc9883a08db98bd876bf295e"
SHAPE = (3080, 3072)
SENTINELS = [(512, 512), (768, 2240), (1536, 1540), (2250, 800), (2450, 2470)]
METADATA = {"CHECKSUM", "DATASUM", "BUNIT", "DATAMIN", "DATAMAX",
            "DSGDNGA", "DSGDNZ", "DSGDQSH", "DSGSCSH",
            "SIMPLE", "BITPIX", "NAXIS", "PCOUNT", "GCOUNT"}


def read_pin(rel, pin):
    raw = (ROOT/rel).read_bytes()
    if sha256(raw).hexdigest() != pin:
        raise ValueError(f"Pin differs: {rel}")
    return json.loads(raw)


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def read_source(row):
    path = ROOT/row["path"]
    before = path.stat()
    if before.st_size != row["byteLength"] or digest(path) != row["sha256"]:
        raise ValueError(f"Input differs: {path.name}")
    with fits.open(path, memmap=False, checksum=True) as hdus:
        hdus.verify("exception")
        if len(hdus) != 1 or hdus[0].verify_checksum() == 0 or hdus[0].verify_datasum() == 0:
            raise ValueError("Present source FITS checksum failed")
        image, header = hdus[0].data.copy(), hdus[0].header.copy()
    after = path.stat()
    if (before.st_size, before.st_mtime_ns, before.st_ino) != (after.st_size, after.st_mtime_ns, after.st_ino):
        raise ValueError("Input changed while reading")
    if image.shape != SHAPE:
        raise ValueError("Input geometry differs")
    return image, header


def make_working(source, covered, gain, zero):
    if not np.isfinite(source).all():
        raise ValueError("Nonfinite input pixels")
    encoded = np.zeros(SHAPE, dtype=np.float32)
    encoded[covered] = (source[covered].astype(np.float64)-zero)/gain
    if not np.all((encoded[covered] > 0) & (encoded[covered] < 1)):
        raise ValueError("A valid pixel collides with the edge or zero sentinel")
    return encoded


def encode_fits(path, image, base_header, source, mask, gain, zero):
    header = base_header.copy()
    for key in METADATA:
        if key in header:
            del header[key]
    header["BUNIT"] = ("1", "Dimensionless value for SPFC/MGC")
    header["DSGDNGA"] = (gain, "Data values per encoded unit")
    header["DSGDNZ"] = (zero, "Data value at encoded zero on valid support")
    header["DSGDQSH"] = mask["sha256"]
    header["DSGSCSH"] = source["sha256"]
    hdu = fits.PrimaryHDU(image, header)
    hdu.add_checksum(when="BKL046 deterministic preparation")
    hdu.writeto(path, overwrite=False, output_verify="exception")


def verify_pixels(actual, expected, covered):
    if actual.shape != SHAPE or actual.dtype.kind != "f" or actual.dtype.itemsize != 4:
        raise ValueError("Stored geometry or encoding differs")
    actual_native = actual.astype(np.float32, copy=False)
    if np.any(actual_native[~covered].view(np.uint32) != 0):
        raise ValueError("Excluded sample is not the positive-zero sentinel")
    if not np.array_equal(actual_native.view(np.uint32), expected.view(np.uint32)):
        raise ValueError("Stored encoded samples differ")


def scientific_cards(header):
    return [card.image for card in header.cards if card.keyword not in METADATA]


def verify_artifact(path, expected, raw, covered, base, gain, zero, source, mask):
    with fits.open(path, memmap=False, checksum=True) as hdus:
        hdus.verify("exception")
        hdu, = hdus
        if hdu.verify_checksum() != 1 or hdu.verify_datasum() != 1:
            raise ValueError("Prepared FITS checksum differs")
        if (hdu.header["SIMPLE"], hdu.header["BITPIX"], hdu.header["NAXIS"]) != (True, -32, 2):
            raise ValueError("Unexpected FITS structure")
        if scientific_cards(hdu.header) != scientific_cards(base):
            raise ValueError("Non-encoding FITS header cards changed")
        if (hdu.header["DSGDNGA"], hdu.header["DSGDNZ"], hdu.header["DSGSCSH"], hdu.header["DSGDQSH"],
                hdu.header["BUNIT"]) != (gain, zero, source["sha256"], mask["sha256"], "1"):
            raise ValueError("Encoding metadata differs")
        verify_pixels(hdu.data, expected, covered)
        before, after = WCS(base, relax=True), WCS(hdu.header, relax=True)
        if not (before.has_celestial and after.has_celestial):
            raise ValueError("Celestial WCS missing")
        x, y = np.meshgrid(np.linspace(0, SHAPE[1]-1, 33), np.linspace(0, SHAPE[0]-1, 33))
        grid = np.column_stack((x.ravel(), y.ravel()))
        a, b = before.all_pix2world(grid, 0), after.all_pix2world(grid, 0)
        if not np.isfinite(a).all() or not np.array_equal(a,b):
            raise ValueError("Sampled WCS differs")
        covered_raw = raw[covered].astype(np.float64)
        restored = hdu.data[covered].astype(np.float64)*gain+zero
        return float(np.max(np.abs(restored-covered_raw)))


def negative_controls(values, covered):
    altered = values.copy()
    good_y, good_x = np.argwhere(covered)[0]
    bad_y, bad_x = np.argwhere(~covered)[0]
    cases = {}
    for name, pos, edit, message in (
        ("changedValidPixel", (good_y, good_x), np.nextafter(values[good_y,good_x], np.float32(1)), "encoded samples"),
        ("changedMaskSentinel", (bad_y, bad_x), np.float32(-0.), "positive-zero sentinel"),
    ):
        altered[pos] = edit
        try:
            verify_pixels(altered, values, covered)
        except ValueError as exc:
            if message not in str(exc):
                raise
            cases[name] = True
        else:
            raise RuntimeError(f"Undetected negative control {name}")
        finally:
            altered[pos] = values[pos]
    return cases


def main():
    subject = read_pin("BKL046-MARS-ZTF-soggetto-scientifico-20261204/soggetto.json", SUBJECT_PIN)
    study = read_pin("BKL046-MARS-ZTF-codifica-MGC-20261204/riscontro.json", STUDY_PIN)
    gain, zero = study["gainDn"], study["dnAtEncodedZero"]
    report = {}
    for field in ("Orion", "M20"):
        source, = (row for row in subject["ztfFrames"] if row["path"].endswith(field+"-sci.fits"))
        mask, = (row for row in subject["ztfFrames"] if row["path"].endswith(field+"-dq.fits"))
        raw, base = read_source(source)
        dq, _ = read_source(mask)
        covered = dq == 0
        if int(covered.sum()) != study["fields"][field]["coveredSamples"]:
            raise ValueError("Input mask differs from reviewed support")
        encoded = make_working(raw, covered, gain, zero)
        path = DEST/f"{field}-pre-spfc-encoded.fits"
        encode_fits(path, encoded, base, source, mask, gain, zero)
        max_err = verify_artifact(path, encoded, raw, covered, base, gain, zero, source, mask)
        if max_err != study["fields"][field]["roundtripMaxAbsoluteDn"]:
            raise ValueError("DN error differs from mapping study")
        output_pin = digest(path)
        # Rebuild under a private temporary name and compare all bytes.
        with tempfile.TemporaryDirectory(dir=DEST) as temp:
            second = Path(temp)/path.name
            encode_fits(second, encoded, base, source, mask, gain, zero)
            if output_pin != digest(second):
                raise ValueError("Prepared FITS reproduction differs")
        report[field] = {
            "output": {"name": path.name, "byteLength": path.stat().st_size, "sha256": output_pin},
            "sourceSha256": source["sha256"], "dqSha256": mask["sha256"], "shape": list(SHAPE),
            "comparedPixels": int(encoded.size), "zeroSentinels": int(np.count_nonzero(~covered)),
            "roundtripMaxAbsoluteDn": max_err, "wcsSamplesIdentical": 1089,
            "encodedSentinelsFitsRows": [[x, y, float(encoded[y,x])] for x,y in SENTINELS],
            "negativeControls": negative_controls(encoded, covered),
        }
    return {
        "schema": "BKL046_MARS_ZTF_PRE_SPFC_ENCODED_INPUTS_V1",
        "scope": "CANDIDATE_PRE_SPFC_WORKING_COPIES",
        "subjectSha256": SUBJECT_PIN, "studySha256": STUDY_PIN,
        "dnPerEncodedUnit": gain, "dnAtEncodedZero": zero, "fields": report,
        "storageOrientationVerified": True, "nativeOrientationVerified": False,
        "admissionRequested": False, "nativeExecutions": 0, "scientificClosures": 0,
    }


print(json.dumps(main(), sort_keys=True, indent=2, allow_nan=False))