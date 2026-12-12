"""Check the largest M42 residual against aperture radius, RAW headroom and Gaia neighbours."""
import csv
from hashlib import sha256
from io import StringIO
import json
from math import asin,cos,degrees,radians,sin,sqrt
import os
from pathlib import Path
import runpy
import sys
import zipfile

ROOT=Path(__file__).parent.parent
DATA=ROOT/"BKL046-CFA-M42-originali-controllo-20261204"
TARGET="3209571889994878336"
REF_PATH=ROOT/"BKL046-M42-GaiaDR4-Canon40D-Square-20261205/verifica.py"
REF_PIN="b656ed269e5bebe21f9c989808ac27d138c9b83199b633b4290bc2e14d6634ce"


def pinned(path,wanted):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=wanted:
        raise ValueError(f"Pin differs for {path.name}")
    return raw


def separation(origin,other):
    ra,dec,dra,ddec=map(radians,(float(origin["ra"]),float(origin["dec"]),
                               float(other["ra"])-float(origin["ra"]),float(other["dec"])-float(origin["dec"])))
    h=sin(ddec/2)**2+cos(dec)*cos(dec+ddec)*sin(dra/2)**2
    return degrees(2*asin(sqrt(min(1,h))))*3600


def main():
    directory,decoder,runtime,vc,output=map(Path,sys.argv[1:])
    pinned(REF_PATH,REF_PIN)
    tool=runpy.run_path(str(REF_PATH))
    method=ROOT/"BKL046-CFA-M42-Square-supporto-con-maschera-20261205/verifica.py"
    pinned(method,"e16b004aa57860a48f9f3ce19e757f383580fa84cbe61fbbf18c585f14eb37c2")
    pins=runpy.run_path(str(method))["PINS"]
    wheel=decoder/"rawpy-0.25.1-cp312-cp312-win_amd64.whl"
    pinned(wheel,pins["decoder"])
    installed=decoder/"packages"
    with zipfile.ZipFile(wheel) as archive:
        for name in archive.namelist():
            if name.startswith("rawpy/") and not name.endswith("/") and archive.read(name)!=(installed/name).read_bytes():
                raise ValueError("Decoder member differs")
    handles=[os.add_dll_directory(str(d)) for d in (installed/"rawpy",vc)]
    sys.path[:0]=[str(installed),str(runtime)]
    import numpy as np
    import rawpy
    predicted,_,eligible=tool["reference"](np)
    evidence=json.loads(pinned(DATA/"dettaglio-fotometria-gaia.json","00a1890bcb331af2510af5f1afff78e291ed6b77d7762c9400c09b2b80d6a676"))
    idx=evidence["sourceIds"].index(TARGET)
    training=np.asarray(evidence["trainingMask"],dtype=bool)
    if training[idx] or not eligible[idx]:
        raise ValueError("Unexpected target scope")
    native=np.asarray(evidence["fluxNativeADU"])
    residuals={}
    for radius,i in ((5,0),(7,1),(9,2)):
        values=native[:,:,1,i,:].mean(axis=-1)
        relmag=2.5*np.log10(predicted/np.median(values,axis=1))
        residuals[str(radius)]=float(relmag[idx]-np.median(relmag[training&eligible]))
    if not np.isclose(residuals["7"],1.3150720528447621,rtol=0,atol=1e-12):
        raise ValueError("Prior residual not reproduced")
    gaia=json.loads(pinned(DATA/"riscontro-gaia-dr3-avanzato.json",pins["riscontro-gaia-dr3-avanzato.json"]))
    manifest=json.loads(pinned(DATA/"acquisizione.json",pins["acquisizione.json"]))
    by_name={r["name"]:r for r in manifest["originals"]}
    per_frame=[]
    for frame in gaia["results"]:
        match,=[r for r in frame["matches"] if r["sourceId"]==TARGET]
        name=frame["name"]
        pinned(DATA/name,by_name[name]["sha256"])
        x,y=2*np.asarray(match["xyGreen"])+.5
        row,col=np.meshgrid(np.arange(round(y)-16,round(y)+17),np.arange(round(x)-16,round(x)+17),indexing="ij")
        with rawpy.imread(str(DATA/name)) as image:
            raw=image.raw_image_visible[row,col]
            white=int(image.white_level)
            green=(row+col)%2==1
            r2=(row-y)**2+(col-x)**2
            per_frame.append({"greenPeakAt7Px":int(raw[green&(r2<=49)].max()),
                              "greenWithin16OfWhiteAt9Px":int((green&(r2<=81)&(raw>=white-16)).sum()),
                              "anyChannelWithin16OfWhiteAt16Px":int(((r2<=256)&(raw>=white-16)).sum()),
                              "white":white,"registrationResidualPx":match["residualSensorPx"]})
    header=json.loads(pinned(DATA/"riscontro-header-fits.json","32d86c45f5db06ede000ceabf06c2fa362edab9248d7a25647c9f86010b475d5"))
    axis=[abs(float(c.split("=")[1].split("/")[0]))*3600 for c in header["OrionNebula2.fit"]["cards"] if c.startswith(("CDELT1","CDELT2"))]
    if len(axis)!=2:
        raise ValueError("WCS scale unavailable")
    raw=pinned(directory/"vicinato.csv","c5459cf15a985a914a8d6de32b543ff6cfb45ea0ba0111a8db04f4d252d25669")
    neighbours=list(csv.DictReader(StringIO(raw.decode("utf-8-sig"))))
    star,=[r for r in neighbours if r["source_id"]==TARGET]
    neighbours=[{"sourceId":r["source_id"],"distanceArcsec":separation(star,r),
                 "gFluxRatio":10**(-.4*(float(r["phot_g_mean_mag"])-float(star["phot_g_mean_mag"])))}
                for r in neighbours if r["source_id"]!=TARGET and r["phot_g_mean_mag"]]
    near=[r for r in neighbours if r["distanceArcsec"]<=9*max(axis)]
    evidence={"target":TARGET,"apertureResidualMag":residuals,"frames":len(per_frame),
              "registrationMedianResidualPx":float(np.median([r["registrationResidualPx"] for r in per_frame])),
              "maxGreenRawFractionOfWhite":max(r["greenPeakAt7Px"]/r["white"] for r in per_frame),
              "greenNearWhitePixelsIn9Px":sum(r["greenWithin16OfWhiteAt9Px"] for r in per_frame),
              "allNearWhitePixelsIn16Px":sum(r["anyChannelWithin16OfWhiteAt16Px"] for r in per_frame),
              "approximateScaleArcsecPerNativePixel":axis,
              "gaiaStarsWithin60Arcsec":len(neighbours),"nearestGaiaArcsec":min(r["distanceArcsec"] for r in neighbours),
              "gaiaStarsInsideEstimated9PxRadius":len(near),"totalNeighbourToTargetGFluxRatio":sum(r["gFluxRatio"] for r in near),
              "localNominalApertureLossAttributed":False,"scientificClosures":0}
    with output.open("x",encoding="utf-8",newline="\n") as out:
        print(json.dumps(evidence,indent=2,sort_keys=True,allow_nan=False),file=out)
    for handle in handles:
        handle.close()


if __name__=="__main__":
    main()