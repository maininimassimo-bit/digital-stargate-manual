"""Compare verified M20 sky cells across four stages of raw ZTF CCD08/Q1 calibration."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import runpy
import sys
import warnings

DATA = Path(r"U:\coordinatore-r4-bkl046\BKL046-ZTF-M20-Raw-CCD08-20261207")
SOURCE = DATA.parent / "BKL046-MARS-ZTF-notti-indipendenti-20261206"
ALIGN = Path(r"O:\BKL046-ZTF-Flat-Substitution-20261207")
FLAT = Path(r"O:\BKL046-ZTF-Flat-CDD08Q1-20261207\flat")
BIAS = Path(r"O:\BKL046-ZTF-Bias-CCD08Q1-20261207\bias")
RUNTIME = Path(r"O:\BKL046-ACS-WFC-runtime-7.2.0")
IDS = ["20180619292442", "20180622292558", "20180708267083", "20180709251007"]
SIZES = [26568000, 25989120, 25925760, 26173440]
STAGES = ["raw", "rowOverscanSubtracted", "masterBiasSubtracted", "highFrequencyFlatApplied", "archivedScience"]
BIAS_PIN = "562c18042f115c28c2edaf72aa9ebfcd788467a77258e45a0da75c8f432c4688"
ALIGN_PIN = "596acfaebc8a18c52d72fd8eb1d1769cde4bd0bcc76a8c2e599e4716925a59ca"


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def digest(value):
    return sha256(value).hexdigest()


def write(path, result):
    with path.open("x", encoding="utf-8", newline="\n") as writer:
        json.dump(result, writer, sort_keys=True, indent=2, allow_nan=False)
        writer.write("\n")


def name(ref):
    return f"ztf_{ref}_000282_zr_c08_o"


def url(ref, kind, filename):
    return f"https://irsa.ipac.caltech.edu/ibe/data/ztf/products/{kind}/{ref[:4]}/{ref[4:8]}/{ref[8:]}/{filename}"


def verify_raw(raw, ref, fits):
    with fits.open(BytesIO(raw), memmap=False) as ff:
        ff.verify("exception")
        need(len(ff) == 9, "Unexpected raw HDU count")
        base, image, strip = (ff[index].header for index in (0, 1, 5))
        need(base["ORIGNAME"] == name(ref) + ".fits" and base["CCD_ID"] == 8
             and base["FILTERID"] == 2, "Unexpected exposure identity")
        need(image["CCD_ID"] == strip["CCD_ID"] == 8
             and image["AMP_ID"] == strip["AMP_ID"] == 0
             and image["AMP_NAME"] == strip["AMP_NAME"] == "F"
             and image["EXTNAME"] == "1" and strip["EXTNAME"] == "5"
             and image["DATASEC"] == strip["DATASEC"]
             == ("[51:3122,1:3080]" if ref in IDS[:2] else "[31:3102,1:3080]")
             and strip["BIASSEC"] == "[3123:3152,1:3080]", "Unexpected image or overscan section")
        values, overscan = ff[1].data, ff[5].data
        need(values.shape == (3080, 3072) and overscan.shape == (3080, 30), "Unexpected raw geometry")
        return base["OBSJD"], values, overscan


def acquire(fits, output):
    records = []
    for ref, size in zip(IDS, SIZES, strict=True):
        filename = f"{ref}.fits.fz"
        partial = DATA / (filename + ".partial")
        published = DATA / filename
        need(partial.exists() != published.exists(), "Ambiguous raw download state")
        raw = (partial if partial.exists() else published).read_bytes()
        obsjd, _, _ = verify_raw(raw, ref, fits)
        need(len(raw) == size, "Raw size differs from HTTP HEAD")
        if partial.exists():
            partial.rename(published)
        records.append(dict(ref=ref, file=filename, bytes=size, sha256=digest(raw),
                            obsjd=obsjd, url=url(ref, "raw", name(ref)+".fits.fz")))
    filename = "20180619-sciimg.fits"
    partial = DATA / (filename + ".partial")
    raw = partial.read_bytes()
    with fits.open(BytesIO(raw), memmap=False) as ff:
        h = ff[0].header
        need(h["ORIGNAME"] == name(IDS[0]) + ".fits" and h["CCDID"] == 8
             and h["QID"] == 1 and ff[0].data.shape == (3080, 3072), "Full science identity differs")
    partial.rename(DATA / filename)
    write(output / "inputs.json", dict(raw=records, june19WholeScience=dict(
        file=filename, bytes=len(raw), sha256=digest(raw),
        url=url(IDS[0],"sci",name(IDS[0])+"_q1_sciimg.fits"))))


def calibration(root, catalog_name, pin, ref, api, fits):
    rows = json.loads(api["checked"](root/catalog_name, pin))["calibrations"]
    row, = [item for item in rows if item["referenceId"] == ref]
    values = fits.getdata(BytesIO(api["checked"](root/row["file"],row["sha256"],row["bytes"])), memmap=False)
    need(row["fitsObservingRosterVerified"] and tuple(row["geometry"]) == values.shape, "Calibration receipt mismatch")
    return row["calibrationId"], values.astype(float)


def alignment_scores(raw, science, good, roi, np):
    # Sparse row-adjacent gradients of the same pixels reduce background dependence.
    mask = (good[1:] & good[:-1])[::4, ::4]
    expected = np.diff(science, axis=0)[::4, ::4][mask]
    scores = []
    for flip_y, flip_x in ((False,False),(False,True),(True,False),(True,True)):
        test = raw[::-1] if flip_y else raw
        test = test[:,::-1] if flip_x else test
        actual = np.diff(test[roi], axis=0)[::4, ::4][mask]
        need(len(actual) >= 500, "Too few gradient samples")
        scores.append(float(np.corrcoef(np.clip(actual,-500.,500.), np.clip(expected,-500.,500.))[0,1]))
    need(np.isfinite(scores).all() and scores[0] >= .85 and scores[0] - max(scores[1:]) >= .5,
         f"Raw detector orientation not established {scores}")
    return scores


def read_pose(record, whole_header, pixels_rows, api, fits, WCS, np):
    ref = record["ref"]
    science, dq, heads = [], [], []
    for role, values in (("science",science),("mask",dq)):
        row = pixels_rows[ref][role]
        data, h = fits.getdata(BytesIO(api["checked"](SOURCE/"ritagli"/row["path"],row["sha256"],row["bytes"])),
                               header=True, memmap=False)
        values.append(data)
        heads.append(h)
    science, dq = science[0].astype(float), dq[0]
    h, mh = heads
    x,y,residual = api["offset_from_wcs"](whole_header,h,science.shape,WCS,np)
    mx,my,mask_residual = api["offset_from_wcs"](whole_header,mh,dq.shape,WCS,np)
    need((x,y) == (mx,my) and dq.shape == science.shape, "Mask and science misaligned")
    obsjd, raw, strip = verify_raw(api["checked"](DATA/record["file"],record["sha256"],record["bytes"]),ref,fits)
    need(abs(obsjd-h["OBSJD"]) < 1e-8 and h["ORIGNAME"] == name(ref)+".fits"
         and h["CCDID"] == 8 and h["QID"] == 1
         and all(h[k]==whole_header[k] for k in ("OBSJD","ORIGNAME","CCDID","QID","CIDBIAS","CIDHIFLT")),
         "Exposure lineage differs")
    bid,bias = calibration(BIAS,"acquisizione-bias.json",BIAS_PIN,ref,api,fits)
    fid,flat = calibration(FLAT,"acquisizione-flat.json",api["FLATS"],ref,api,fits)
    need(bid == h["CIDBIAS"] and fid == h["CIDHIFLT"]
         and raw.shape == bias.shape == flat.shape, "Applied calibration differs")
    roi = slice(y,y+science.shape[0]),slice(x,x+science.shape[1])
    good = (dq==0)&np.isfinite(science)&np.isfinite(bias[roi])&np.isfinite(flat[roi])&(flat[roi]>0)
    scores = alignment_scores(raw.astype(float),science,good,roi,np)
    row_overscan = np.median(strip,axis=1)
    raw_patch = raw[roi].astype(float)
    debiased_overscan = raw_patch - row_overscan[roi[0],None]
    debiased = debiased_overscan - bias[roi]
    flattened = debiased / (flat[roi] / np.median(flat[np.isfinite(flat)&(flat>0)]))
    report = dict(ref=ref, calibrationBiasId=bid, calibrationFlatId=fid,
                  detectorOriginXY0=[x,y], wcsMaxDifferenceArcsec=max(residual,mask_residual),
                  gradientCorrelationIdentityFlipXFlipYFlipXY=scores,
                  overscanRowMedianP10P50P90Dn=np.percentile(row_overscan,[10,50,90]).tolist(),
                  wholeQuadrantRawMedianDn=float(np.median(raw)),
                  wholeQuadrantAfterOverscanMedianDn=float(np.median(raw-row_overscan[:,None])))
    return (report, WCS(h).celestial, np.array([raw_patch,debiased_overscan,debiased,flattened,science]), good)


def common_cells(poses, np):
    half, step = 32,64
    _, anchor, data, _ = poses[1]
    height,width = data.shape[1:]
    yy,xx = np.meshgrid(np.arange(half,height-half+1,step), np.arange(half,width-half+1,step),indexing="ij")
    world = anchor.pixel_to_world(xx.ravel(), yy.ravel())
    cube = np.full((len(poses),len(STAGES),xx.size),np.nan)
    for i,(_, wcs, arrays, good) in enumerate(poses):
        px,py = wcs.world_to_pixel(world)
        h,w = good.shape
        for j in np.flatnonzero(np.isfinite(px)&np.isfinite(py)):
            x,y = round(float(px[j])),round(float(py[j]))
            if half <= x <= w-half and half <= y <= h-half:
                cut = slice(y-half,y+half),slice(x-half,x+half)
                ok = good[cut]
                if int(ok.sum()) >= .8*step*step:
                    cube[i,:,j] = np.median(arrays[:,cut[0],cut[1]][:,ok],axis=1)
    results = []
    common = np.isfinite(cube).all(axis=(0,1))
    need(common.sum() >= 20, "Insufficient common sky across the four nights")
    for late in (0,2,3):
        difference = cube[1][:,common] - cube[late][:,common]
        difference_summary = [dict(zip(STAGES,vector.tolist(),strict=True)) for vector in
                              np.percentile(difference,[10,50,90],axis=1)]
        results.append(dict(bright=IDS[1], control=IDS[late], commonCells=int(common.sum()),
                            contrastsP10P50P90Dn=difference_summary))
    return results


def measure(fits, WCS, np, output, report_file):
    need(digest((ALIGN/"misura.py").read_bytes()) == ALIGN_PIN, "Alignment helper differs")
    api = runpy.run_path(str(ALIGN/"misura.py"))
    headers = api["reference_headers"](ALIGN)
    needed = json.loads((output/"inputs.json").read_bytes())
    need([r["ref"] for r in needed["raw"]] == IDS,"Frozen raw roster differs")
    full = needed["june19WholeScience"]
    headers[IDS[0]] = fits.getheader(BytesIO(api["checked"](DATA/full["file"],full["sha256"],full["bytes"]))).tostring().encode("ascii")
    items = json.loads(api["checked"](SOURCE/"acquisizione-v3.json",api["SCIENCE"]))["inputs"]
    rows = {ref:{row["role"]:row for row in items if row["referenceId"] == ref} for ref in IDS}
    poses = [read_pose(record, fits.Header.fromstring(headers[record["ref"]].decode("ascii"),sep=""),
                       rows,api,fits,WCS,np) for record in needed["raw"]]
    result = dict(schema="BKL046_ZTF_M20_RAW_CALIBRATION_SCREEN_V1",
                  inputsSha256=digest((output/"inputs.json").read_bytes()),
                  protocolSha256=digest(Path(__file__).read_bytes()), independentlySlotMatched=common_cells(poses,np),
                  exposures=[p[0] for p in poses], pixInsightStarted=False, scientificClosures=0,
                  limits=["Local per-row median overscan, not ZTF's full pipeline.",
                          "No low-frequency flat or detector nonlinearity correction in the replay.",
                          "The paired observations do not identify the cause of the background increase."])
    write(report_file,result)


if __name__ == "__main__":
    sys.path.insert(0,str(RUNTIME))
    import astropy
    from astropy.io import fits
    from astropy.wcs import FITSFixedWarning, WCS
    import numpy as np
    need(np.__version__=="2.3.5" and astropy.__version__=="7.2.0", "Unexpected scientific runtime")
    warnings.filterwarnings("ignore",category=FITSFixedWarning)
    here = Path(__file__).resolve().parent
    if sys.argv[1:] == ["freeze"]:
        acquire(fits,here)
    else:
        need(len(sys.argv)==2 and Path(sys.argv[1]).name==sys.argv[1], "Pass an output basename")
        measure(fits,WCS,np,here,here/sys.argv[1])
