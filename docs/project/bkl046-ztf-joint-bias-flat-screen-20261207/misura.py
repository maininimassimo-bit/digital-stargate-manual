"""Screen paired bias/flat changes on the same sky cells in each ZTF field."""
from hashlib import sha256
from io import BytesIO
from itertools import combinations
import json
from pathlib import Path
import runpy
import sys
import warnings

ALIGNMENT = "596acfaebc8a18c52d72fd8eb1d1769cde4bd0bcc76a8c2e599e4716925a59ca"
BIAS = "562c18042f115c28c2edaf72aa9ebfcd788467a77258e45a0da75c8f432c4688"
CELL = 64
HALF = CELL // 2


def assert_ok(value, message):
    if not value:
        raise ValueError(message)


def terms(science, b0, b1, f0, f1):
    flat = science * (f0/f1 - 1)
    bias = (b0-b1)/f0
    interaction = (b0-b1)*(1/f1 - 1/f0)
    return flat, bias, interaction


def self_test(np):
    observations = np.array([45.,120.,500.])
    b0, b1, f0, f1 = 220.,225.,1.02,1.04
    delta = (observations*f0 + b0 - b1)/f1 - observations
    np.testing.assert_allclose(sum(terms(observations,b0,b1,f0,f1)),delta,rtol=0,atol=1e-12)


def catalog(root, name, pin, api, fits):
    rows = json.loads(api["checked"](root/name,pin))["calibrations"]
    assert_ok(len(rows)==8 and all(row["fitsObservingRosterVerified"] for row in rows), "Unexpected calibration roster")
    result = {}
    for row in rows:
        raw = api["checked"](root/row["file"],row["sha256"],row["bytes"])
        pixels = fits.getdata(BytesIO(raw),memmap=False)
        assert_ok(list(pixels.shape)==row["geometry"],"Calibration geometry differs")
        result[row["referenceId"]] = row,pixels
    return result


def read_poses(field, rows, header_bytes, root, biases, flats, api, fits, WCS, np):
    poses, missing = [],[]
    for ref, pair in rows.items():
        if pair["science"]["field"] != field:
            continue
        if ref not in header_bytes:
            missing.append(ref)
            continue
        full = fits.Header.fromstring(header_bytes[ref].decode("ascii"),sep="")
        arrays, headers = {},{}
        for role, item in pair.items():
            raw = api["checked"](root/"ritagli"/item["path"],item["sha256"],item["bytes"])
            arrays[role],headers[role] = fits.getdata(BytesIO(raw),header=True,memmap=False)
        pixels,dq = arrays["science"],arrays["mask"]
        bias, bias_data = biases[ref]
        flat, flat_data = flats[ref]
        assert_ok(all(full[key]==headers["science"][key] for key in ("OBSJD","ORIGNAME","CCDID","QID","CIDBIAS","CIDHIFLT","CIDLOFLT"))
                  and full["CIDBIAS"]==bias["calibrationId"] and full["CIDHIFLT"]==flat["calibrationId"],
                  "Calibration lineage differs")
        assert_ok(pixels.shape==dq.shape and bias_data.shape==flat_data.shape==(full["NAXIS2"],full["NAXIS1"]),
                  "Data geometry differs")
        x,y,_ = api["offset_from_wcs"](full,headers["science"],pixels.shape,WCS,np)
        mx,my,_ = api["offset_from_wcs"](full,headers["mask"],dq.shape,WCS,np)
        assert_ok((x,y)==(mx,my),"Detector origin mismatch")
        poses.append((ref,WCS(headers["science"]).celestial,pixels,dq,x,y,full["CIDLOFLT"]))
    assert_ok(len(poses)>=3 and len({pose[-1] for pose in poses})==1, "Inconsistent measured field or starflat ID")
    return poses, missing


def observations(poses, references, biases, flats, np):
    _, anchor, data, _, _, _, _ = poses[0]
    height,width = data.shape
    yy,xx = np.meshgrid(np.arange(HALF,height-HALF+1,CELL),np.arange(HALF,width-HALF+1,CELL),indexing="ij")
    yy,xx = yy.ravel(),xx.ravel()
    coordinates = anchor.pixel_to_world(xx,yy)
    cubes, valid_counts = [],[]
    for ref,wcs,science,dq,offset_x,offset_y,_ in poses:
        x,y = wcs.world_to_pixel(coordinates)
        measurements = np.full((len(references)+1,5,len(xx)),np.nan)
        for i in np.flatnonzero(np.isfinite(x)&np.isfinite(y)):
            px,py = round(float(x[i])),round(float(y[i]))
            if not (HALF<=px<=science.shape[1]-HALF and HALF<=py<=science.shape[0]-HALF):
                continue
            cut = slice(py-HALF,py+HALF),slice(px-HALF,px+HALF)
            detector = slice(py-HALF+offset_y,py+HALF+offset_y),slice(px-HALF+offset_x,px+HALF+offset_x)
            mask = (dq[cut]==0)&np.isfinite(science[cut])
            for alternate in references:
                b = biases[alternate][1][detector]
                f = flats[alternate][1][detector]
                mask &= np.isfinite(b)&np.isfinite(f)&(f>0)
            if np.count_nonzero(mask)<.8*CELL**2:
                continue
            old = science[cut][mask].astype(float)
            b0 = biases[ref][1][detector][mask].astype(float)
            f0 = flats[ref][1][detector][mask].astype(float)
            original_median = np.median(old)
            measurements[0,:,i] = [original_median,0.,0.,0.,0.]
            for j,alternate in enumerate(references,1):
                b1 = biases[alternate][1][detector][mask].astype(float)
                f1 = flats[alternate][1][detector][mask].astype(float)
                f,b,mixed = terms(old,b0,b1,f0,f1)
                new = old + f+b+mixed
                measurements[j,:,i] = [np.median(new),np.median(f),np.median(b),np.median(mixed),np.median(new-old)]
        valid_counts.append(int(np.count_nonzero(np.isfinite(measurements[0,0]))))
        cubes.append(measurements)
    data = np.asarray(cubes)
    common = np.isfinite(data).all(axis=(0,1,2))
    assert_ok(np.count_nonzero(common)>=20,"Insufficient common sky footprint")
    return data[:,:,:,common], valid_counts


def field_report(poses, references, data, counts, np):
    count = data.shape[-1]
    nights = []
    for i,pose in enumerate(poses):
        stats = []
        for j, alternate in enumerate(references,1):
            values = data[i,j]
            stats.append(dict(calibrationObservation=alternate,
                flatMedianAbsCellP90Dn=float(np.percentile(abs(values[1]),90)),
                biasMedianAbsCellP90Dn=float(np.percentile(abs(values[2]),90)),
                interactionMedianAbsCellP90Dn=float(np.percentile(abs(values[3]),90)),
                combinedMedianAbsCellP90Dn=float(np.percentile(abs(values[4]),90))))
        nights.append(dict(observation=pose[0],alternateStats=stats))
    pairs = []
    for i,j in combinations(range(len(poses)),2):
        comparisons = data[j,:,0] - data[i,:,0]
        before = float(np.median(comparisons[0]))
        changed = np.median(comparisons[1:],axis=1)
        pairs.append(dict(first=poses[i][0],second=poses[j][0],originalMedianPairedDn=before,
                          commonCalibrationMedianPairedDn={ref:float(value) for ref,value in zip(references,changed,strict=True)},
                          maxAbsoluteChangeOfMedianDn=float(np.max(np.abs(changed-before))),
                          selectedCellCount=count))
    return dict(commonCells=count, validCellsByObservation=counts, originalStarflatId=poses[0][-1],
                pairwiseContrasts=pairs, nightStats=nights)


def main(science_root, flat_root, bias_root, alignment, runtime, output):
    sys.path.insert(0,str(runtime))
    from astropy.io import fits
    from astropy.wcs import FITSFixedWarning,WCS
    import numpy as np
    assert_ok(np.__version__=="2.3.5","Runtime is different")
    warnings.filterwarnings("ignore",category=FITSFixedWarning)
    self_test(np)
    assert_ok(sha256((alignment/"misura.py").read_bytes()).hexdigest()==ALIGNMENT,"Alignment source differs")
    api = runpy.run_path(str(alignment/"misura.py"))
    flats = catalog(flat_root,"acquisizione-flat.json",api["FLATS"],api,fits)
    biases = catalog(bias_root,"acquisizione-bias.json",BIAS,api,fits)
    assert_ok(flats.keys()==biases.keys(),"Calibration observations differ")
    science = {}
    for row in json.loads(api["checked"](science_root/"acquisizione-v3.json",api["SCIENCE"]))["inputs"]:
        science.setdefault(row["referenceId"],{})[row["role"]] = row
    headers = api["reference_headers"](alignment)

    results = {}
    for field in ("Orion","M20"):
        references = [ref for ref,(row,_) in biases.items() if row["field"]==field]
        poses,missing = read_poses(field,science,headers,science_root,biases,flats,api,fits,WCS,np)
        assert_ok(len(references)==4,"Unexpected alternate calibration roster")
        data,counts = observations(poses,references,biases,flats,np)
        results[field] = field_report(poses,references,data,counts,np)
        results[field]["omittedObservations"] = missing
    report=dict(schema="BKL046_ZTF_JOINT_BIAS_FLAT_SCREEN_V1",biasAcquisitionSha256=BIAS,
                flatAcquisitionSha256=api["FLATS"],alignmentSourceSha256=ALIGNMENT,fields=results,
                linearizedHighFrequencyStageOnly=True,nativeExecutions=0,scientificClosures=0)
    with output.open("x", encoding="utf-8", newline="\n") as writer:
        json.dump(report,writer,sort_keys=True,indent=2)
        writer.write("\n")


if __name__ == "__main__":
    main(*(Path(value) for value in sys.argv[1:]))
