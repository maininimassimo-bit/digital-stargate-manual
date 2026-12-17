"""Bound flat substitution on actual science cutouts with verified detector offsets."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
import warnings

SCIENCE = "89d7b856c9d2c24017503382e4aa2102ae81da54da2e4b3d4f5131100e70254a"
FLATS = "7aa8d4f1c418d631ae43dee671376cdbe039193ac3159c8c0895151a2ecc1781"
HEADER_PINS = {
    "header": "7bc59a1deab0b10f05712a38ab8dc299ae79054fa0d1cc9b9a4bdefed535018e",
    "header-recheck": "0d7036eb81831f14323601b168fd39edf585343cbc76f8ec2b522d25ff1fc1e2",
}
TILE = 64


def checked(path, expected, size=None):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != expected or (size is not None and len(raw) != size):
        raise ValueError(f"Pin differs: {path.name}")
    return raw


def reference_headers(root):
    available = {}
    for folder, pin in HEADER_PINS.items():
        manifest = json.loads(checked(root/folder/"header-manifest.json", pin))
        if manifest["sourceAcquisitionSha256"] != SCIENCE:
            raise ValueError("Header receipt has wrong acquisition")
        for record in manifest["fullScienceHeaders"]:
            if "file" not in record:
                continue
            raw = checked(root/folder/record["file"],record["sha256"],record["bytes"])
            if record["observation"] in available and available[record["observation"]] != raw:
                raise ValueError("Repeated headers differ")
            available[record["observation"]] = raw
    return available


def offset_from_wcs(full, cut, shape, WCS, np):
    c1, c2 = WCS(full).celestial, WCS(cut).celestial
    if not c1.has_celestial or not c2.has_celestial:
        raise ValueError("Missing source or cutout celestial WCS")
    floats = np.asarray(c1.wcs.crpix) - np.asarray(c2.wcs.crpix)
    if not np.all(np.isfinite(floats)) or np.max(abs(floats-np.rint(floats))) > 1e-8:
        raise ValueError("Cutout origin is not an integer detector offset")
    x0, y0 = (int(value) for value in np.rint(floats))
    height,width = shape
    if not (0 <= x0 <= full["NAXIS1"]-width and 0 <= y0 <= full["NAXIS2"]-height):
        raise ValueError("Cutout origin exceeds the full detector")
    x,y = np.meshgrid(np.linspace(0,width-1,5),np.linspace(0,height-1,5))
    delta = c1.pixel_to_world(x+x0,y+y0).separation(c2.pixel_to_world(x,y)).arcsec
    if not np.isfinite(delta).all() or delta.max() > 0.001:
        raise ValueError("Full image and cutout WCS do not align")
    return x0,y0,float(delta.max())


def stats(science, dq, original, alternate, np):
    valid = (dq == 0) & np.isfinite(science) & np.isfinite(original) & np.isfinite(alternate) & (original > 0) & (alternate > 0)
    if np.count_nonzero(valid) < TILE**2:
        raise ValueError("Too little common support")
    delta = np.zeros(science.shape,dtype=float)
    delta[valid] = science[valid] * (original[valid] / alternate[valid] - 1)
    baseline = float(np.median(science[valid]))
    if baseline <= 0:
        raise ValueError("Nonpositive sky reference")
    cells = []
    for y in range(0,science.shape[0]-TILE+1,TILE):
        for x in range(0,science.shape[1]-TILE+1,TILE):
            roi = slice(y,y+TILE),slice(x,x+TILE)
            mask = valid[roi]
            if np.count_nonzero(mask) >= .8*TILE**2:
                cells.append(np.median(delta[roi][mask]))
    if len(cells) < 4:
        raise ValueError("Insufficient supported tiles")
    return dict(pixelCount=int(valid.sum()), qualifiedTiles=len(cells), medianOriginalSkyDn=baseline,
                signedMedianPixelDeltaDn=float(np.median(delta[valid])),
                absolutePixelDeltaP50P90P99Dn=np.percentile(abs(delta[valid]),[50,90,99]).tolist(),
                absoluteTileMedianDeltaP50P90P99Dn=np.percentile(np.abs(cells),[50,90,99]).tolist(),
                tileMedianDeltaP90RelativePct=float(np.percentile(np.abs(cells),90)/baseline*100))


def self_test(np):
    shape = (128,128)
    science, flat, dq = np.full(shape,100.), np.ones(shape), np.zeros(shape,dtype=int)
    exact = stats(science,dq,flat,flat,np)
    assert exact["absoluteTileMedianDeltaP50P90P99Dn"] == [0,0,0]
    change = stats(science,dq,flat,flat*1.25,np)
    np.testing.assert_allclose(change["absoluteTileMedianDeltaP50P90P99Dn"],[20]*3,rtol=0,atol=1e-10)


def main(source, flats_root, headers_root, runtime, output):
    sys.path.insert(0,str(runtime))
    from astropy.io import fits
    from astropy.wcs import FITSFixedWarning, WCS
    import numpy as np
    if np.__version__ != "2.3.5":
        raise ValueError("Unexpected scientific runtime")
    warnings.filterwarnings("ignore", category=FITSFixedWarning)
    self_test(np)
    header_bytes = reference_headers(headers_root)
    acquisition = json.loads(checked(source/"acquisizione-v3.json",SCIENCE))
    flat_receipt = json.loads(checked(flats_root/"acquisizione-flat.json",FLATS))
    flats = {}
    for item in flat_receipt["calibrations"]:
        raw = checked(flats_root/item["file"],item["sha256"],item["bytes"])
        pixels = fits.getdata(BytesIO(raw),memmap=False).astype(np.float64)
        if tuple(item["geometry"]) != pixels.shape or not item["fitsObservingRosterVerified"]:
            raise ValueError("Flat geometry or observing roster differs")
        valid = np.isfinite(pixels) & (pixels > 0)
        flats[item["referenceId"]] = item, pixels / np.median(pixels[valid])
    if len(flats) != 8:
        raise ValueError("Incomplete flat roster")
    science = {}
    for item in acquisition["inputs"]:
        science.setdefault(item["referenceId"],{})[item["role"]] = item
    missing, reports = [], []
    for ref, pair in science.items():
        if ref not in header_bytes:
            missing.append(ref)
            continue
        full = fits.Header.fromstring(header_bytes[ref].decode("ascii"),sep="")
        arrays, headers = {}, {}
        for role, item in pair.items():
            raw = checked(source/"ritagli"/item["path"],item["sha256"],item["bytes"])
            arrays[role],headers[role] = fits.getdata(BytesIO(raw),header=True,memmap=False)
        pixels,dq = arrays["science"],arrays["mask"]
        original, original_flat = flats[ref]
        if dq.shape != pixels.shape or original_flat.shape != (full["NAXIS2"],full["NAXIS1"]):
            raise ValueError("Geometry mismatch")
        if any(full[key] != headers["science"][key] for key in ("OBSJD","ORIGNAME","CCDID","QID","CIDHIFLT")) or full["CIDHIFLT"] != original["calibrationId"]:
            raise ValueError("Full science and cutout lineage differs")
        x,y,residual = offset_from_wcs(full,headers["science"],pixels.shape,WCS,np)
        mask_x,mask_y,mask_residual = offset_from_wcs(full,headers["mask"],dq.shape,WCS,np)
        if (x,y) != (mask_x,mask_y):
            raise ValueError("Science and DQ detector origins differ")
        cut = slice(y,y+pixels.shape[0]),slice(x,x+pixels.shape[1])
        trials = []
        for other,(item, flat) in flats.items():
            if other != ref and item["field"] == original["field"]:
                report = stats(pixels,dq,original_flat[cut],flat[cut],np)
                trials.append(dict(alternateFlatDate=item["date"],alternateCalibrationId=item["calibrationId"],**report))
        reports.append(dict(field=original["field"],observation=ref,appliedCalibrationId=original["calibrationId"],
                            detectorOriginXY0=[x,y],wcsMaxDifferenceArcsec=max(residual,mask_residual),alternates=trials))
    evidence=dict(schema="BKL046_ZTF_CALIBRATION_FLAT_SUBSTITUTION_SCREEN_V1",
                  flatAcquisitionSha256=FLATS,scienceAcquisitionSha256=SCIENCE,headerManifestPins=HEADER_PINS,
                  availableFlats=len(flats),omittedScienceHeaders=missing,observations=reports,
                  linearizedFlatSubstitutionOnly=True,nativeExecutions=0,scientificClosures=0)
    with output.open("x", encoding="utf-8", newline="\n") as writer:
        json.dump(evidence,writer,sort_keys=True,indent=2)
        writer.write("\n")


if __name__ == "__main__":
    main(*(Path(value) for value in sys.argv[1:]))
