"""Compare preselected group-3 sky controls in the matched A826 detector originals."""
from contextlib import ExitStack
from hashlib import sha256
import json
from pathlib import Path
import sys
import warnings

root, work, runtime, output = map(Path, sys.argv[1:])
sys.path.insert(0, str(runtime))
import numpy as np
from astropy.io import fits

previous = root / "BKL046-30Dor-A826-OH-cielo-lampada-scienza-20261204" / "confronta-grezzi.py"
old = previous.read_bytes()
pin = "585c5f8490c1a7f8b933a883df6a8e8b88d2b9a481c66a4a4a625eb40b8bd8d5"
if sha256(old).hexdigest() != pin:
    raise ValueError("Pinned detector comparison source differs")
before, sep, _ = old.decode().partition("\nchannels = []")
if not sep:
    raise ValueError("Pinned detector comparison entry changed")
before = before.replace("root, runtime, output = map(Path, sys.argv[1:])", "root, runtime, output = paths")
ctx = {"paths": (root, runtime, output)}
exec(compile(before, str(previous), "exec"), ctx)
catalog = root / "BKL046-30Dor-A826-tabelle-effettive-ESO-20261204" / "M.MUSE.2023-07-03T08-28-46.633.fits"
cat_pin = "ef92a7c8373689c29ec77e88d28d5a7c5e8d3dac3702a4414786f3521f9f5f9b"
if sha256(catalog.read_bytes()).hexdigest() != cat_pin:
    raise ValueError("Exact sky catalog differs")
with fits.open(catalog) as hdus:
    table = hdus["LINES"].data.copy()
wave, flux, line_group = table["lambda"].astype(float), table["flux"].astype(float), table["group"]
valid = (table["dq"] == 0) & np.isfinite(wave) & np.isfinite(flux) & (flux > 0)

def clustered(label, center, width):
    sel = valid & (np.abs(wave-center) <= width)
    nominal = sel & (line_group == 3)
    if not nominal.any():
        raise ValueError(f"No group-3 line at {label}")
    centroid = float(np.average(wave[nominal], weights=flux[nominal]))
    return {"label": label, "targetAngstrom": center, "catalogWeightedCentroidAngstrom": centroid,
            "group3FractionWithinWindow": float(flux[nominal].sum()/flux[sel].sum()),
            "catalogGroup3FluxWithinWindow": float(flux[nominal].sum()),
            "catalogHalfWindowAngstrom": width,
            "lines": [dict(wave=float(w), flux=float(f), name=n.strip())
                      for w, f, n in zip(wave[nominal], flux[nominal], table["name"][nominal], strict=True)]}
controls = [clustered(*key) for key in (("ha-adjacent",6568.780,.2),("6499",6498.728,.33),
                                       ("8345",8344.600,.35),("8399",8399.171,.33),("8452",8452.256,.33))]
labels = list(ctx["originals"])
variants = (("narrow", .625, 1.25, 2.5), ("wide", 1.0, 2.0, 3.75))
all_rows = {r["label"]: {spec[0]: [] for spec in variants} for r in controls}
with ExitStack() as stack:
    opened = {name: stack.enter_context(fits.open(path, memmap=True))
              for name, (path, _) in ctx["originals"].items()}
    tr = stack.enter_context(fits.open(ctx["context"]["sources"]["TRACE_TABLE"], memmap=False))
    wc = stack.enter_context(fits.open(ctx["context"]["sources"]["WAVECAL_TABLE"], memmap=False))
    exptime = {name: float(handle[0].header["EXPTIME"]) for name, handle in opened.items()}
    for ifu in range(1,25):
        channel = f"CHAN{ifu:02}"
        traces = {int(row["SliceNo"]): row for row in tr[channel].data}
        waves = {int(row["SliceNo"]): row for row in wc[channel].data}
        if set(traces) != set(range(1,49)) or set(waves) != set(traces):
            raise ValueError("Incomplete trace and wavelength tables")
        images = [ctx["context"]["trim"](h[channel]) for h in opened.values()]
        for control in controls:
            center = control["catalogWeightedCentroidAngstrom"]
            ctx["context"]["pair_center"] = center
            for i in range(1,49):
                x,y,w = ctx["context"]["extract_table"](traces[i],waves[i])
                samples = np.stack([image[y,x] for image in images])
                finite = np.isfinite(w) & np.all((samples>0)&(samples<=65500),axis=0)
                dist = w[finite]-center
                v = samples[:,finite]
                for mode, half, inner, outer in variants:
                    bins = (abs(dist)<=half, (dist>=-outer)&(dist<=-inner), (dist>=inner)&(dist<=outer))
                    if min(int(np.count_nonzero(idx)) for idx in bins)<8:
                        continue
                    q = np.stack([np.quantile(v[:,idx],[.25,.5],axis=1) for idx in bins])
                    values=(q[0]-.5*(q[1]+q[2])).T
                    all_rows[control["label"]][mode].append((ifu,i,values))
        del images
        print(channel,file=sys.stderr,flush=True)

summary={}
for label, modes in all_rows.items():
    by_mode={}
    for mode, rows in modes.items():
        data=np.asarray([values for _,_,values in rows])
        if not len(data):
            raise ValueError(f"No matched detector samples at {label}")
        tallies={}
        for i, name in enumerate(labels):
            tallies[name]={}
            for k, quantile in enumerate(("q25","q50")):
                signal=data[:,i,k]
                q={"medianAdu":float(np.median(signal)),"positive":int(np.count_nonzero(signal>0))}
                if name.startswith("science"):
                    sky=data[:,0,k]
                    delta=signal/exptime[name]-sky/exptime["sky"]
                    ratios=np.divide(signal[sky>0]/exptime[name],sky[sky>0]/exptime["sky"])
                    q["medianRawRateDeltaAduPerSec"]=float(np.median(delta))
                    q["medianRawRateRatioPositiveSky"]=float(np.median(ratios)) if len(ratios) else None
                tallies[name][quantile]=q
        by_mode[mode]={"n":len(rows),"ifuCount":len({ifu for ifu,_,_ in rows}),"values":tallies,
                       "byIfuMedian":{str(ifu):np.median([v for j,_,v in rows if j==ifu],axis=0).tolist()
                                      for ifu in sorted({i for i,_,_ in rows})}}
    summary[label]=by_mode
report={"schema":"BKL046_A826_RAW_OH_GROUP3_CONTROLS_V1","catalogSha256":cat_pin,"sourceCodeSha256":pin,
        "exposures":[{"kind":name,"inputSha256":value[1],"exposureSec":exptime[name]}
                     for name,value in ctx["originals"].items()],"controls":controls,"summary":summary,
        "historicalSkyFluxRecovered":False,"physicalSubtractionRecovered":False,
        "nativeExecutions":0,"scientificClosures":0}
with output.open("x", encoding="utf-8",newline="\n") as out:
    print(json.dumps(report,indent=2,sort_keys=True,allow_nan=False),file=out)
