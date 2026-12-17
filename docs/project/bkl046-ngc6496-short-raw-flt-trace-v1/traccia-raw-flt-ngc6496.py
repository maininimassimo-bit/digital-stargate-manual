"""Trace the NGC6496 count discrepancy from calibrated FLT back to archived RAW."""
from collections import defaultdict
from contextlib import ExitStack
from hashlib import file_digest
import json
from pathlib import Path
import sys

sys.path.insert(0, r"O:\BKL046-ACS-WFC-runtime-7.2.0")
from astropy.io import fits
import numpy as np

base = Path(__file__).resolve().parent


def need(ok, message):
    if not ok:
        raise ValueError(message)


def sha(path):
    with path.open("rb") as stream:
        return file_digest(stream,"sha256").hexdigest()


def image(h, chip, expected_units):
    match, = [x for x in h if x.name == "SCI" and x.header["CCDCHIP"] == chip]
    need(match.header["BUNIT"].upper() == expected_units, expected_units)
    need(all(match.header[k] == 1.0 for k in ("LTM1_1","LTM2_2")), chip)
    return match


def patch(hd, xy, cap):
    x,y = xy
    need(cap <= x < hd.shape[1]-cap and cap <= y < hd.shape[0]-cap, (hd.name,xy))
    return np.s_[y-cap:y+cap+1,x-cap:x+cap+1]


def read_regions(raw, flt, point, cap):
    chip = point["chip"]
    r = image(raw,chip,"COUNTS")
    f = image(flt,chip,"ELECTRONS")
    values = [r.header[k]-f.header[k] for k in ("LTV1","LTV2")]
    need(all(int(d)==d for d in values), values)
    xy = point["xy"]
    raw_xy = [v+int(dx) for v,dx in zip(xy,values,strict=True)]
    p = patch(f,xy,cap)
    raw_stamp = np.asarray(r.section[patch(r,raw_xy,cap)],float)
    flt_stamp = np.asarray(f.section[p],float)
    dq, err = (np.asarray(flt[k,f.ver].section[p]) for k in ("DQ","ERR"))
    good = np.isin(dq,[0,64]) & np.isfinite(raw_stamp) & np.isfinite(flt_stamp)
    good &= np.isfinite(err) & (err>0)
    return raw_stamp, flt_stamp, good, raw_xy


def bounds(values):
    return dict(n=len(values), quantiles=[float(v) for v in np.quantile(values,[0,.1,.5,.9,1])])


def main():
    cfg = json.loads((base/"manifest-acquisizione.json").read_bytes())
    original_path = base/"riscontro-flusso-ngc6496.json"
    previous = json.loads(original_path.read_bytes())
    rows = []
    cap = 22
    rr = np.hypot(*np.mgrid[-cap:cap+1,-cap:cap+1])
    with ExitStack() as stack:
        exposures = []
        input_hashes = {}
        for root in previous["roots"]:
            pair = []
            for kind in ("raw","flt"):
                name = f"{root}_{kind}.fits"
                path = base/kind/name
                expected = cfg["files"][name]["sha256"]
                need(sha(path)==expected,name)
                input_hashes[name] = expected
                h=stack.enter_context(fits.open(path,memmap=False))
                need(h[0].header["ROOTNAME"].lower()==root and h[0].header["EXPTIME"]==30,root)
                pair.append(h)
            exposures.append(pair)
        for row in previous["results"]:
            if not any(m["radius"]==3 and m["sky"]==[16,22] and m["status"]=="MEASURED"
                       for m in row.get("measures",[])):
                continue
            stamps = [read_regions(*pair,point,cap) for pair,point in zip(exposures,row["points"],strict=True)]
            common = stamps[0][2] & stamps[1][2]
            measure = rr<=3
            sky = common & (rr>=16) & (rr<=22)
            need(common[measure].all() and sky.sum()>=100,row["gaiaDR3"])
            measurements=[]
            for raw,flt,_,xy in stamps:
                dn, elec = (float((x[measure]-np.median(x[sky])).sum()) for x in (raw,flt))
                need(min(dn,elec)>0,row["gaiaDR3"])
                local_corr = float(np.corrcoef(raw[measure],flt[measure])[0,1])
                measurements.append(dict(rawDN=dn,fltElectrons=elec,rawXY=xy,
                                         rawFltCorePixelCorrelation=local_corr))
            rows.append(dict(gaiaDR3=row["gaiaDR3"],skyPixels=int(sky.sum()),
                             rawSecondToFirst=measurements[1]["rawDN"]/measurements[0]["rawDN"],
                             fltSecondToFirst=measurements[1]["fltElectrons"]/measurements[0]["fltElectrons"],
                             chips=[p["chip"] for p in row["points"]], visits=measurements))
    by_chip = defaultdict(list)
    for row in rows:
        by_chip["/".join(map(str,row["chips"]))].append(row["rawSecondToFirst"])
    summary=dict(raw= bounds([x["rawSecondToFirst"] for x in rows]),
                 flt=bounds([x["fltSecondToFirst"] for x in rows]),
                 rawByPhysicalChipPair={key:bounds(v) for key,v in by_chip.items()},
                 rawFltCorrelation=bounds([v["rawFltCorePixelCorrelation"] for x in rows for v in x["visits"]]))
    output=dict(exposures=previous["roots"], sourceResultSha256=sha(original_path), inputSha256=input_hashes,
                aperturePx=3, skyAnnulusPx=[16,22], summary=summary, sources=rows,
                rootCauseEstablished=False, scientificClosures=0)
    payload=(json.dumps(output,indent=2,sort_keys=True,allow_nan=False)+"\n").encode()
    result=base/"riscontro-raw-flt-ngc6496.json"
    if sys.argv[1:]==["--verify"]:
        need(result.read_bytes()==payload,"Read-back differs")
    else:
        need(not sys.argv[1:],"Unknown arguments")
        with result.open("xb") as stream:
            stream.write(payload)
    print(json.dumps(summary))


if __name__=="__main__":
    main()
