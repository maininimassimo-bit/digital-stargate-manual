"""Measure calibrated OH contrasts in the archived A826 and separate-fit sky cubes."""
from hashlib import file_digest,sha256
import json
from pathlib import Path
import sys

root, work, runtime, output = map(Path, sys.argv[1:])
sys.path.insert(0,str(runtime))
import numpy as np
from astropy.io import fits

a_id="ADP.2016-07-14T14:17:17.826"
s_id="ADP.2016-07-14T14:17:17.849"
full=root/"BKL046-30Dor-MUSE-cubo-ESO-20261203"/"ADP.2016-07-14T14-17-17.826.fits"
a_pin="c8c26b9698ad05b9aa9cf030da85e43c91c877dea4d75bf692b071263d3686a1"
download=(work/"acquisizione.json").read_bytes()
d_pin="f5c295b788dfcb1a2fbbce468320b0a3cd0471f63f2040bdd045957cbfc3c355"
if sha256(download).hexdigest()!=d_pin:
    raise ValueError("SODA inventory differs")
files={r["name"]:(work/r["file"],r["sha256"]) for r in json.loads(download)}
if set(files)!={"sky-6499","sky-8345","sky-8399","sky-8452"}:
    raise ValueError("Incomplete SODA control census")
labels=[("6499",6498.728),("8345",8344.600),("8399",8399.171),("8452",8452.256)]
def check(path,pin):
    with path.open("rb") as f:
        if file_digest(f,"sha256").hexdigest()!=pin:
            raise ValueError(f"Different cube original: {path.name}")
def summarise_mask(v,mask):
    sampled=v[mask]
    if not len(sampled):
        raise ValueError("Insufficient finite spatial support")
    tiles=[float(np.median(v[y:y+24,x:x+24][piece]))
           for y in range(0,v.shape[0],24) for x in range(0,v.shape[1],24)
           if (piece:=mask[y:y+24,x:x+24]).sum()>=48]
    return {"pixels":len(sampled),"median":float(np.median(sampled)),
            "q10":float(np.quantile(sampled,.1)),"q90":float(np.quantile(sampled,.9)),
            "tileCount":len(tiles),"positiveTiles":sum(x>0 for x in tiles),
            "medianTile":float(np.median(tiles))}
def measure(cube, archive_id, nominal, rv):
    h=cube[0].header
    if h["ARCFILE"]!=archive_id+".fits":
        raise ValueError("Unexpected archive ID")
    if archive_id==s_id and h["PROV1"]!="MUSE.2014-08-19T08:39:12.569.fits":
        raise ValueError("Unexpected source sky")
    ext=cube["DATA"]
    data=ext.data
    header=ext.header
    step=header["CD3_3"]
    if header["CTYPE3"]!="AWAV" or header["BUNIT"]!="10**(-20)*erg/s/cm**2/Angstrom" or step!=1.25:
        raise ValueError("Unexpected wavelength or flux scale")
    wave=header["CRVAL3"]+(np.arange(1,data.shape[0]+1)-header["CRPIX3"])*step
    beta=rv/299792.458
    mapped=nominal*np.sqrt((1+beta)/(1-beta))
    k=int(np.argmin(abs(wave-mapped)))
    if not 8<=k<data.shape[0]-8 or min(abs(wave-mapped))>step/2:
        raise ValueError("Insufficient coverage about nominal line")
    window=data[k-8:k+9].astype(float)
    sky_channels=np.array([0,1,2,14,15,16])
    common=np.isfinite(window[sky_channels]).all(axis=0)&np.isfinite(window[7:10]).all(axis=0)
    level=np.mean(window[sky_channels],axis=0)
    q25=common&(level<=np.quantile(level[common],.25))
    result={}
    for center in (4,8,12):
        # Same central-bin contrast at the target and two displaced positions.
        contrast=window[center]-.5*(window[center-2]+window[center+2])
        result[str(center-8)]={"full":summarise_mask(contrast,common&np.isfinite(contrast)),
                              "faintQuartile":summarise_mask(contrast,q25&np.isfinite(contrast))}
    integrated=np.sum(window[7:10]-level,axis=0)*step
    result["integratedThreeBins"]={"full":summarise_mask(integrated,common),
                                  "faintQuartile":summarise_mask(integrated,q25)}
    return {"centerAirAngstrom":float(wave[k]),"mappedNominalAngstrom":float(mapped),
            "contrast":result}
check(full,a_pin)
results=[]
with fits.open(full,memmap=True) as a:
    for label, center in labels:
        s_path, s_pin=files[f"sky-{label}"]
        check(s_path,s_pin)
        with fits.open(s_path,memmap=True) as sky:
            results.append({"label":label,"skySha256":s_pin,
                            "science":measure(a,a_id,center,-.74),
                            "sameRawSkySeparateFit":measure(sky,s_id,center,-.68)})
report={"schema":"BKL046_A826_CALIBRATED_OH_GROUP3_CONTROLS_V1","scienceCubeSha256":a_pin,
        "skyCutoutInventorySha256":d_pin,"measurements":results,
        "skyCubeUsesIndependentFit":True,"pairedSkyAndScienceSpaxels":False,
        "historicalSkyFluxRecovered":False,"scientificClosures":0,"nativeExecutions":0}
with output.open("x", encoding="utf-8",newline="\n") as out:
    print(json.dumps(report,indent=2,sort_keys=True,allow_nan=False),file=out)
