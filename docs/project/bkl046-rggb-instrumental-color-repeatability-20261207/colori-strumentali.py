"""Measure instrumental color repeatability on shared support in two real RGGB sequences."""
from hashlib import sha256
import json
from pathlib import Path
import sys

M8_DRIVER = "951a588ea4107e4fab0801c64480b4397869b4e72420a87d87625da99377c321"
IC_DRIVER = "327ee65ef9e3f31561467cd913d4f16b8913b0172141aac11e448e5062112b35"
OUTCOLORS = ("R-G","B-G")

def verified(path,expected):
    raw = path.read_bytes()
    if sha256(raw).hexdigest()!=expected:
        raise ValueError(f"{path.name}: pin differs")
    return raw.decode("utf-8-sig")

source, packages, dll, output = map(Path, sys.argv[1:])
m8 = source/"BKL046-CFA-M8-M20-Debayer-Sensibilita-Temporale-20261207"/"sensibilita-temporale.py"
ic = source/"BKL046-CFA-IC1805-Debayer-Sensibilita-Temporale-20261207"/"sensibilita-temporale-ic1805.py"

def setup(path, digest, cutoff, args):
    text = verified(path,digest)
    env = {}
    saved = sys.argv
    try:
        sys.argv = [str(path),*map(str,args)]
        exec(compile(text[:text.index(cutoff)],str(path),"exec"),env)
    finally:
        sys.argv = saved
    return env

left = setup(m8,M8_DRIVER,"\narchive = ",(source, output))
np = left["np"]

def color_rows(data, env):
    n = env["N"]
    measure = env["measure"]
    results = {}
    for cal, name in enumerate("AB"):
        results[name] = {}
        for ci, color in zip((0,2),OUTCOLORS,strict=True):
            layers = data[cal,[ci,1]]
            support = (layers[:,:,:,0]>1e-8).all(axis=(0,1,2))
            norm = np.divide(layers[:,:,:,1],layers[:,:,:,0],out=np.zeros_like(layers[:,:,:,1]),
                             where=layers[:,:,:,0]>1e-8)
            flux = measure(norm.reshape(-1,n,n),support)
            if flux is None:
                results[name][color] = {"state":"INSUFFICIENT_SHARED_COLOR_APERTURE"}
                continue
            flux = flux.reshape(2,2,2)
            if min(flux.ravel()) <= 0:
                results[name][color] = {"state":"NONPOSITIVE_FLUX","fluxByChannelRouteHalf":flux.tolist()}
                continue
            magnitudes = -2.5*np.log10(flux[0]/flux[1])*1000
            results[name][color] = {"state":"MEASURED","fluxByChannelRouteHalf":flux.tolist(),
                "colorMilliMagnitudesByRouteHalf":magnitudes.tolist(),
                "absoluteHalfDifferenceMmag":np.abs(magnitudes[:,0]-magnitudes[:,1]).tolist(),
                "debayerMinusDirectAverageMmag":float((magnitudes[1]-magnitudes[0]).mean()),
                "commonCorePixels":int((support&env["AP"]).sum()),
                "commonBackgroundPixels":int((support&env["RING"]).sum())}
    return results

def summarize(rows):
    results = {}
    for cal in "AB":
        results[cal] = {}
        for color in OUTCOLORS:
            keep = [r[cal][color] for r in rows.values() if r[cal][color]["state"]=="MEASURED"]
            if len(keep)<5:
                raise ValueError("Insufficient measured color sample")
            half = np.array([v["absoluteHalfDifferenceMmag"] for v in keep])
            signed = [v["debayerMinusDirectAverageMmag"] for v in keep]
            results[cal][color] = {
                "stars":len(keep),"medianAndP90HalfDifferenceMmagByRoute":np.percentile(half,[50,90],axis=0).tolist(),
                "debayerMinusDirectMmagP10P50P90":np.percentile(signed,[10,50,90]).tolist(),
                "starsWithSmallerHalfDifferenceAfterDebayer":int((half[:,1]<half[:,0]).sum())}
    return results

archive = source/"BKL046-CFA-M8-M20-input-calibrati-v2"/"BKL046-CFA-M8-M20-mosaici-calibrati-v2.zip"
with archive.open("rb") as stream:
    if left["file_digest"](stream,"sha256").hexdigest()!=left["ZIP_PIN"]:
        raise ValueError("Changed M8/M20 mosaic archive")
with left["ZipFile"](archive) as z:
    files,maps = left["load_inputs"](z)
    m8_results = {key:color_rows(left["build"](z,[m[key] for m in maps],files).sum(axis=3),left)
                  for key in left["old"]["rows"]}
right = setup(ic,IC_DRIVER,"\ncommon = temporal_text",(output,source,packages,dll))
ic_results = {key:color_rows(cube.sum(axis=3),right) for key,cube in right["cubes"].items()}
results = {"m8m20":m8_results,"ic1805":ic_results}
report = {"schema":"BKL046_REAL_RGGB_INSTRUMENTAL_COLOR_REPEATABILITY_V1",
          "pins":{"m8TemporalDriver":M8_DRIVER,"icTemporalDriver":IC_DRIVER,
                  "m8Prior":left["BASELINE"],"icPrior":right["BASELINE_PIN"]},
          "methods":["directCfa","debayerFirst"],"colorFormula":"-2.5 log10(channel / green)",
          "commonSupportAcrossBothChannelsRoutesAndHalves":True,"absoluteColorCalibrated":False,
          "outputScaleNativePixels":.5,"dropWidthNativePixels":.8,
          "fields":{name:{"candidateStars":len(rows),"summary":summarize(rows),"rows":rows}
                    for name,rows in results.items()},"nativeExecutions":0,"scientificClosures":0}
with output.open("x", encoding="utf-8",newline="\n") as writer:
    writer.write(json.dumps(report,sort_keys=True,indent=2,allow_nan=False)+"\n")
