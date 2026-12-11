"""Inject separate subpixel data and WCS perturbations into the pinned Orion verifier."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys

ROOT = Path("O:/")
PINS = {
    "verifier": "4b947a5414c60eb3dd84121a82da392146531fd4162696f73b952a0ec9206cad",
    "interpolator": "1d096422d8b73c963f3b54fec99d3506af42f521773d74e2d51e8eafcc0c2af3",
    "receipt": "41ec073f4050587a5e672f06771329ab8434ff9e9b368f9bbb6b0a00c0ebbe4e",
    "candidate": "3a24df2759b38dc4b715eb484094f707a67d7ffaa37717290e1884eb5528ea3d",
}


def pinned(path, expected):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != expected:
        raise ValueError(f"Unexpected source: {path.name}")
    return raw


def module(path, pin, args=()):
    namespace = {"__name__": "pinned_dependency", "__file__": str(path)}
    raw = pinned(path, pin)
    previous = sys.argv
    try:
        sys.argv = [str(path), *map(str, args)]
        exec(compile(raw, str(path), "exec"), namespace)
    finally:
        sys.argv = previous
    return namespace


def execute():
    included = ROOT / "BKL046-MARS-ZTF-Composizione-Gaia-NTFS-v3-20261207/candidata-pjsr.js"
    text = pinned(included, PINS["candidate"])
    if (text.count(b'Object.is(row[x], expected[y*width+x])') != 1
            or text.count(b'ops.assertWorkingWcs(scope, working)') != 1):
        raise ValueError("Candidate grid checks differ")
    verifier = module(ROOT / "BKL046-MARS-ZTF-XISF-custodia-20261204/verifica.py", PINS["verifier"],
                      (Path("U:/coordinatore-r4-bkl046"), ROOT / "BKL046-ACS-WFC-runtime-7.2.0",
                       ROOT, ROOT, ROOT))
    interpolation = module(ROOT / "BKL046-MARS-ZTF-Interpolazione-DQ-Comune-20261207/misura.py",
                           PINS["interpolator"])
    np, fits = verifier["np"], verifier["fits"]
    interpolation["controls"](np)
    folder = ROOT / "BKL046-MARS-ZTF-ingressi-codificati-20261204-r2"
    receipt = json.loads(pinned(folder / "riscontro.json", PINS["receipt"]))
    declaration = receipt["fields"]["Orion"]["output"]
    source = pinned(folder / declaration["name"], declaration["sha256"])
    if len(source) != declaration["byteLength"]:
        raise ValueError("Unexpected byte count")
    parse, ns = verifier["product_parser"]()
    with fits.open(BytesIO(source), checksum=True, memmap=False) as stack:
        header, base = stack[0].header.copy(), stack[0].data.astype(np.float32)
    width = base.shape[1]
    gradient = np.broadcast_to((np.arange(width, dtype=np.float32) % 113 - 56) / 131072, base.shape)
    keep = base != 0
    values = gradient[keep]
    med = np.partition(values, len(values) // 2)[len(values) // 2]
    output = np.zeros(base.shape, dtype=np.float32)
    output[keep] = (base[keep].astype(float) - values.astype(float) + float(med)).astype(np.float32)

    def holder(data, wcs):
        return verifier["fixture_data"](wcs, data.astype("<f4", copy=False).tobytes(), ns)

    scope = dict(operation=verifier["OPERATION"], field="Orion")
    baseline, model = (holder(data, header) for data in (base, gradient))
    bound = 1e-6

    def verify(treatment):
        result = verifier["verify_orion_product"](scope, parse=parse, source=source,
                    baseline=baseline, model=model, treatment=treatment, allowed_wcs_arcsec=bound)
        if result["pixels"] != 9461760 or result["gridSamples"] != 1089:
            raise ValueError("Full grid was not checked")
        return dict(status="ACCEPTED", validatedPixels=result["pixels"], wcsSamples=result["gridSamples"],
                    maximumWcsArcsec=result["wcsMaxArcsec"]["treatment"])

    def denied(treatment, expected):
        try:
            verify(treatment)
        except ValueError as exc:
            if str(exc) != expected:
                raise
            return dict(status="REFUSED", reason=str(exc))
        raise ValueError("Perturbation was accepted")

    # Nested pixel tests change only a single fully supported tile in the saved treatment.
    clean = next(
        (y, x) for y in range(256, base.shape[0] - 256, 64)
        for x in range(256, base.shape[1] - 256, 64)
        if keep[y:y+36, x:x+36].all()
    )
    y, x = clean
    tile = output[y:y+36, x:x+36].astype(float)
    nominal = tile[2:-2, 2:-2]
    offset = interpolation["shift_for"](0.025, 247.5)
    (linear, cubic), flags = interpolation["resample"](tile, np.zeros_like(tile, dtype=np.uint16),
                                                       *offset, np)
    if flags.any():
        raise ValueError("Expected complete support on the injectible tile")

    changed_wcs = header.copy()
    changed_wcs["CRPIX1"] += offset[0]
    changed_wcs["CRPIX2"] += offset[1]
    almost_same_wcs = header.copy()
    almost_same_wcs["CRPIX1"] += 1e-7
    cases = {
        "identity": verify(holder(output, header)),
        "withinWcsTolerance": verify(holder(output, almost_same_wcs)),
        "wcsOnly": denied(holder(output, changed_wcs), "ZTF_XISF_WCS_DRIFT"),
    }
    for kind, variant in (("bilinear", linear), ("cubic", cubic)):
        data = output.copy()
        changed = variant.astype(np.float32)
        count = int((changed != nominal).sum())
        if not count:
            raise ValueError("No pixel changed in resampling test")
        data[y+2:y+34, x+2:x+34] = changed
        cases[f"{kind}PixelsOnly"] = dict(**denied(holder(data, header), "ZTF_XISF_TREATMENT_PIXELS"),
            changedPixels=count, maxAbsoluteEncodedDelta=float(np.abs(changed - nominal).max()))
        cases[f"{kind}PixelsAndWcs"] = denied(holder(data, changed_wcs), "ZTF_XISF_TREATMENT_PIXELS")
    return dict(schema="BKL046_ZTF_ORION_GRID_INVARIANT_SUBPIXEL_V1", pins=dict(**PINS, data=declaration["sha256"]),
                injectedShiftPx=0.025, directionDegrees=247.5, changedTileTopLeft=[x+2, y+2],
                wcsBoundArcsec=bound, cases=cases, syntheticModel=True,
                canonicalAdmissionRequested=False, scientificClosures=0, nativeExecutions=0)


if __name__ == "__main__":
    output = Path(sys.argv[1])
    raw = (json.dumps(execute(), sort_keys=True, indent=2, allow_nan=False) + "\n").encode()
    if output.exists():
        if output.read_bytes() != raw:
            raise ValueError("Replay differs")
    else:
        with output.open("xb") as writer:
            writer.write(raw)
    print(sha256(raw).hexdigest())
