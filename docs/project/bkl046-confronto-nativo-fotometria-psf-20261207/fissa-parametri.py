"""Bind the reference photometry parameters to the frozen image roster."""
from hashlib import file_digest, sha256
from io import BytesIO
import json
from math import isfinite
from pathlib import Path
import re
import sys


ORION = "BKL046-ZTF-Orion-Poisson-GLS-20261207/fonti"
M20 = "BKL046-ZTF-M20-PSF-Stelle-Reali-20261207/fonti"
INPUT = "BKL046-Confronto-Nativo-Fotometria-Ingressi-20261207/manifest.json"
PINS = {
    INPUT: "c7d371c17bef7610680c4d699d09b09e9d76bb9450360013f63d9eb4c838e272",
    ORION + "/acquisizione-orion.json": "3a861f1adef9b68014c63d0399735b2297717e1cd3a8e1b03d69a1bb60cfdb44",
    ORION + "/recupero-orion.json": "0b686ec3f7ff4d7e5a498d535d4056039947b726fcf63a006a205f8ca2963a42",
    ORION + "/orion.py": "c687688c8bbf398da34451119b29a8a247d67018a9d2630042bf8025497e164f",
    M20 + "/psf/acquisizione-psf.json": "682b63da336622757257545de6a2218e1a7c19d1cfa9fd2eed4f640c3c7256db",
    M20 + "/profondita.json": "21407fcfa50cfdcb884e33fdde53fc14d6f6261600c6490c51461be83dea1781",
    M20 + "/fit-congiunto-stack.py": "c275b936b3c5851ae90bc9d7c881812987b47b1f6bf8c9d3717fc3fec83313ff",
    M20 + "/stelle-orione.py": "8d14a444e8982151e6fc89fa847dafa98c366473fdb5a45417aa59e698bb3aaa",
    "BKL046-ZTF-M20-Larghezza-PSF-Riservata-20261207/riscontro.json":
        "2770245ec6b408766547de020655a5f32bf354fca37e9cd379766c04d9cb625a",
}


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def pinned(root, path, pin):
    raw = (root / path).read_bytes()
    require(sha256(raw).hexdigest() == pin, "SOURCE_PIN:" + path)
    return raw


def unique(pattern, contents):
    found = re.findall(pattern, contents)
    require(len(found) == 1, "LOG_METRIC_COUNT")
    return found[0]


def index(rows, fields):
    output = {}
    for row in rows:
        if row.get("unavailable"):
            continue
        key = tuple(row[name] for name in fields)
        require(key not in output and "sha256" in row, "INDEX_SCOPE")
        output[key] = row
    return output


def archive_path(parent, entry, expected):
    require(entry["file"] == expected, "CALIBRATION_FILE_NAME")
    return parent + "/" + expected


def psf_record(root, parent, entry, expected, fwhm, fits, np):
    path = archive_path(parent, entry, expected)
    with fits.open(BytesIO(pinned(root, path, entry["sha256"]))) as hdu:
        hdu.verify("exception")
        data = hdu[0].data.astype(float)
        hdr = hdu[0].header
        require(data.shape == (23, 23) and np.isfinite(data).all()
                and abs(float(data.sum())-1) <= 1e-5 and hdr["PIXELSUM"] == 1,
                "PSF_NORMALIZATION")
        require(abs(hdr["FWHM"]-fwhm) <= 1e-7, "PSF_FWHM_MISMATCH")
        negative = float(-np.minimum(data, 0).sum())
        require(0 <= negative <= .02 and np.unravel_index(data.argmax(), data.shape) == (11,11),
                "PSF_SUPPORT")
    return dict(relativePath=path, sha256=entry["sha256"], shape=[23,23], clippedNegativeMass=negative)


def assemble(root):
    sys.path.insert(0, str(root / "BKL046-ACS-WFC-runtime-7.2.0"))
    import numpy as np
    from astropy.io import fits
    require(np.__version__ == "2.3.5", "REFERENCE_NUMPY_VERSION")
    inputs = {path: pinned(root, path, digest) for path, digest in PINS.items()}
    manifest = json.loads(inputs[INPUT])
    require(manifest["schema"] == "BKL046_NATIVE_PHOTOMETRY_DATA_MANIFEST_V1"
            and manifest["nativeLaunchAllowed"] is False, "INPUT_SCOPE")
    acquisition = index(json.loads(inputs[ORION + "/acquisizione-orion.json"].decode("utf-8-sig"))
                        + json.loads(inputs[ORION + "/recupero-orion.json"].decode("utf-8-sig")),
                        ("ref", "kind"))
    empirical = "sciimgdaopsfcent.fits"
    log = "sciimlog.txt"
    require(set(acquisition) == {(visit, role) for visit in manifest["orion"]["exposures"]
                                 for role in (empirical, log)}, "ORION_ROSTER")
    m20_index = index(json.loads(inputs[M20 + "/psf/acquisizione-psf.json"].decode("utf-8-sig")), ("ref",))
    depth = json.loads(inputs[M20 + "/profondita.json"])
    m20_records = [pair[side] for pair in depth["pairs"] for side in ("bright", "dark")]
    m20_depth = {row["ref"]: row for row in m20_records}
    require(len(m20_records) == len(m20_depth) == 10
            and set(m20_index) == {(visit,) for visit in manifest["m20"]["exposures"]}
            and set(m20_depth) == set(manifest["m20"]["exposures"]), "M20_ROSTER")
    models = {}
    for name in ("orion", "m20"):
        visits = {}
        for visit, images in manifest[name]["exposures"].items():
            field = "000408" if name == "orion" else "000282"
            prefix = f"ztf_{visit}_{field}_zr_c08_o_q1_"
            if name == "orion":
                log_entry = acquisition[visit, log]
                log_path = archive_path(ORION, log_entry, prefix + log)
                raw = pinned(root, log_path, log_entry["sha256"])
                require(f"/ztf_{visit}_{field}_zr_c08_o_q1.fits".encode() in raw
                        and b"inpquadimg" in raw, "LOG_PROVENANCE")
                fwhm, noise = map(float, unique(rb"mag-limit from semi-empirical formula = [-\d.]+ mag "
                    rb"\(inputs: zp=0 mag, fwhm=([\d.]+) pix, snrlim=5, sigmapix=([\d.]+) DN", raw))
                zp = float(unique(rb"absolute photometric calibration zero point = ([\d.]+) mag", raw))
                source = dict(relativePath=log_path, sha256=log_entry["sha256"])
                entry = acquisition[visit, empirical]
                parent = ORION
            else:
                fwhm, noise, zp = (m20_depth[visit][key] for key in ("fwhmPix", "sigmaPixDn", "zpMag"))
                source = dict(relativePath=M20 + "/profondita.json", sha256=PINS[M20 + "/profondita.json"])
                entry = m20_index[visit,]
                parent = M20 + "/psf"
            require(all(isfinite(x) and x > 0 for x in (fwhm, noise, zp)), "NONFINITE_CALIBRATION")
            science = images["sciimg"]
            science_path = root / science["relativePath"]
            with science_path.open("rb") as stream:
                require(file_digest(stream,"sha256").hexdigest() == science["archiveSha256"],
                        "SCIENCE_PIN")
            with fits.open(science_path, lazy_load_hdus=True) as image:
                header = image[0].header
                require(int(header["FIELDID"]) == int(field) and int(header["CCDID"]) == 8
                        and int(header["QID"]) == 1 and header["FILTER"] == "ZTF_r"
                        and abs(float(header["MAGZP"]) - zp) <= 1e-5
                        and float(header["GAIN"]) > 0 and float(header["SATURATE"]) > 0,
                        "IMAGE_CALIBRATION_MISMATCH:" + visit)
                gain, saturation = float(header["GAIN"]), float(header["SATURATE"])
            visits[visit] = dict(fwhmPixels=fwhm, noiseSigmaDn=noise, zeroPointMag=zp,
                gain=gain, saturation=saturation, metadataSource=source, scienceFitsSha256=science["fitsSha256"],
                empiricalPsf=psf_record(root,parent,entry,prefix+empirical,fwhm,fits,np))
        models[name] = visits
    widths = json.loads(inputs["BKL046-ZTF-M20-Larghezza-PSF-Riservata-20261207/riscontro.json"])
    require(widths["orionFactor"] == 1.05 and widths["commonStars"] == 30, "WIDTH_REFERENCE")
    return dict(schema="BKL046_PHOTOMETRY_REFERENCE_PARAMETERS_V1", pins=PINS, visits=models,
                referenceExtraction=dict(stampPixels=[9,9], gaussianSubpixelsPerAxis=4,
                    fwhmToSigma=2.354820045, allowedMaskBitPositions=[1,11],
                    maxFractionalGridMismatchPixels=.02, saturationFraction=.8,
                    backgroundBasis=["constant","x","y"], empiricalPsfMaxNegativeMass=.02,
                    empiricalPsfCentralPixel=[11,11], m20OrionWidthFactor=widths["orionFactor"]),
                nativeOperatorVerified=False, nativeLaunchAllowed=False, scientificClosures=0)


if __name__ == "__main__":
    result = assemble(Path(sys.argv[1]))
    raw = (json.dumps(result, indent=2, allow_nan=False, sort_keys=True) + "\n").encode()
    target = Path(sys.argv[2])
    if len(sys.argv) == 4 and sys.argv[3] == "--verify":
        require(target.read_bytes() == raw, "PARAMETERS_CHANGED")
    else:
        require(len(sys.argv) == 3, "UNEXPECTED_ARGUMENTS")
        with target.open("xb") as stream:
            stream.write(raw)
    print(sha256(raw).hexdigest())
