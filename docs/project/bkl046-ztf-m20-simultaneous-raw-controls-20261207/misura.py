"""Compare complete raw ZTF Q1 quadrants acquired simultaneously with M20."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
DATA = Path(r"U:\coordinatore-r4-bkl046\BKL046-ZTF-M20-Raw-Controlli-20261207")
M20 = DATA.parent / "BKL046-ZTF-M20-Raw-CCD08-20261207"
M20_RECEIPT = HERE.parent / M20.name / "inputs.json"
PIPELINE = HERE.parent / "BKL046-ZTF-M20-Log-Pipeline-20261207" / "riscontro.json"
IDS = ("20180619292442", "20180622292558", "20180708267083", "20180709251007")
CCDS = (8, 12, 14, 15)
M20_PIN = "9100da906661ee9610534f51f583437bf2d2450f3beadf8da9da03b2a0f0c5f4"
PIPELINE_PIN = "a78de61a34678697c24a137efabecd73bc91f32c968528c1a595a9265cb5a6e7"


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def digest(content):
    return sha256(content).hexdigest()


def read(path, expected=None):
    raw = path.read_bytes()
    if expected is not None:
        need(digest(raw) == expected, f"Source bytes changed: {path.name}")
    return raw


def write(filename, payload):
    with (HERE / filename).open("x", encoding="utf-8", newline="\n") as writer:
        json.dump(payload, writer, sort_keys=True, indent=2, allow_nan=False)
        writer.write("\n")


def basename(ref, ccd):
    return f"ztf_{ref}_000282_zr_c{ccd:02d}_o"


def read_quadrant(raw, ref, ccd, fits, np):
    with fits.open(BytesIO(raw), memmap=False) as ff:
        ff.verify("exception")
        need(len(ff) == 9, "Unexpected raw FITS channel count")
        base, image, overscan = (ff[i].header for i in (0,1,5))
        need(base["ORIGNAME"] == basename(ref, ccd)+".fits" and base["CCD_ID"] == ccd
             and base["FILTERID"] == 2, "Unbound exposure")
        need(image["CCD_ID"] == overscan["CCD_ID"] == ccd and image["AMP_ID"] == overscan["AMP_ID"] == 0
             and image["AMP_NAME"] == overscan["AMP_NAME"] and image["EXTNAME"] == "1"
             and overscan["EXTNAME"] == "5", "Unbound image/overscan pair")
        for key,width in (("DATASEC",3072),("BIASSEC",30)):
            section = image[key]
            match = re.fullmatch(r"\[(\d+):(\d+),1:3080\]",section)
            need(bool(match) and int(match[2])-int(match[1])+1 == width and overscan[key] == section,
                 f"Unbound raw section: {key}")
        values, strip = ff[1].data, ff[5].data
        need(values.shape == (3080,3072) and strip.shape == (3080,30)
             and np.isfinite(values).all() and np.isfinite(strip).all(), "Invalid raw quadrant pixels")
        return base["OBSJD"], image["AMP_NAME"], values, strip


def paths(ref,ccd):
    filename = f"{ref}.fits.fz" if ccd == 8 else basename(ref,ccd)+".fits.fz"
    return (M20 if ccd == 8 else DATA)/filename


def freeze(fits, np):
    anchor = {entry["ref"]:entry for entry in json.loads(read(M20_RECEIPT,M20_PIN))["raw"]}
    records = []
    for ref in IDS:
        for ccd in CCDS:
            path = paths(ref,ccd)
            partial = path.with_suffix(".fz.partial")
            source = partial if ccd != 8 and partial.exists() else path
            need(not (source == partial and path.exists()), "Ambiguous raw exposure path")
            raw = read(source, anchor[ref]["sha256"] if ccd == 8 else None)
            obsjd,amp,_,_ = read_quadrant(raw,ref,ccd,fits,np)
            need(abs(obsjd-anchor[ref]["obsjd"]) < 1e-8, "Time not matched to M20")
            filename = basename(ref,ccd)+".fits.fz"
            records.append(dict(ref=ref,ccd=ccd,obsjd=obsjd,amplifier=amp,bytes=len(raw),sha256=digest(raw),
                                url=f"https://irsa.ipac.caltech.edu/ibe/data/ztf/products/raw/{ref[:4]}/{ref[4:8]}/{ref[8:]}/{filename}"))
    for entry in records:
        final = paths(entry["ref"],entry["ccd"])
        partial = final.with_suffix(".fz.partial")
        if partial.exists():
            need(digest(read(partial)) == entry["sha256"], "Input changed before publication")
            partial.rename(final)
    write("inputs.json",dict(m20ReceiptSha256=M20_PIN,pipelineComparisonSha256=PIPELINE_PIN,raw=records))


def measure_one(raw, overscan, np):
    # Use the same inner detector grid across epochs. There is no sky reprojection or DQ mask.
    pedestal = np.median(overscan,axis=1)
    raw = raw[128:2944,128:2944].astype(float)
    corrected = raw - pedestal[128:2944,None]
    tile = 256
    grid = raw.shape[0]//tile
    def medians(image):
        return np.median(image.reshape(grid,tile,grid,tile),axis=(1,3)).ravel()
    return np.array([medians(raw),medians(corrected)]), np.percentile(pedestal,[10,50,90]).tolist()


def measure(output, fits, np):
    checked_inputs = read(HERE/"inputs.json")
    rows = json.loads(checked_inputs)["raw"]
    need([(r["ref"],r["ccd"]) for r in rows] == [(ref,ccd) for ref in IDS for ccd in CCDS], "Unexpected roster")
    pipeline = json.loads(read(PIPELINE,PIPELINE_PIN))
    probes, report = {}, []
    for row in rows:
        key = row["ref"],row["ccd"]
        raw = read(paths(*key),row["sha256"])
        need(len(raw) == row["bytes"], "File size changed")
        obsjd,amp,values,strip = read_quadrant(raw,*key,fits,np)
        need(obsjd == row["obsjd"] and amp == row["amplifier"],"Exposure metadata changed")
        probes[key],strip_summary = measure_one(values,strip,np)
        report.append(dict(ref=key[0],ccd=key[1],overscanRowMediansP10P50P90Dn=strip_summary,
                           rawAndCorrectedMedianDetectorTileDn=np.median(probes[key],axis=1).tolist()))
    comparisons = []
    for ccd in CCDS:
        for ref in (IDS[0],IDS[2],IDS[3]):
            delta = probes[(IDS[1],ccd)]-probes[(ref,ccd)]
            comparisons.append(dict(ccd=ccd,bright=IDS[1],control=ref,detectorTiles=delta.shape[1],
                                    rawTileContrastP10P50P90Dn=np.percentile(delta[0],[10,50,90]).tolist(),
                                    correctedTileContrastP10P50P90Dn=np.percentile(delta[1],[10,50,90]).tolist(),
                                    calibratedWholeQuadrantContrastDn=pipeline["comparisons"][str(ccd)][ref]["observedMedianDifferenceDn"]))
    write(output,dict(schema="BKL046_ZTF_M20_CONTEMPORANEOUS_RAW_CONTROLS_V1",
                      inputsSha256=digest(checked_inputs),protocolSha256=digest(read(Path(__file__))),
                      comparisons=comparisons,readouts=report,scientificClosures=0,nativeExecutions=0,
                      limitations=["Inner detector tiles have fixed pixel coordinates, with no DQ mask or sky matching.",
                                   "Corrected values remove the local median overscan per row only.",
                                   "Calibrated pipeline values cover the whole quadrant and use a different estimator."]))


if __name__ == "__main__":
    sys.path.insert(0,str(HERE.parent/"BKL046-ACS-WFC-runtime-7.2.0"))
    import astropy
    from astropy.io import fits
    import numpy as np
    need(np.__version__ == "2.3.5" and astropy.__version__ == "7.2.0","Unexpected scientific runtime")
    need(len(sys.argv)==2 and Path(sys.argv[1]).name==sys.argv[1],"Pass an output basename")
    output = sys.argv[1]
    if output == "freeze":
        freeze(fits,np)
    else:
        measure(output,fits,np)
