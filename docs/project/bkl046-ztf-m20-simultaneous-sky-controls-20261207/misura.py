"""Compare contemporaneous ZTF sky levels on paired, DQ-clean celestial cells."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
import warnings

SCIENCE = "89d7b856c9d2c24017503382e4aa2102ae81da54da2e4b3d4f5131100e70254a"
PLAN = "22d4d6bb53d0d2459a9f8558c6601e90e8d816fe317e6498435948734164fea3"
EXPOSURES = ("20180619292442","20180622292558","20180708267083","20180709251007")
BRIGHT = EXPOSURES[1]
CELL = 16


def read(path, pin, size=None):
    raw = path.read_bytes()
    if sha256(raw).hexdigest()!=pin or (size is not None and len(raw)!=size):
        raise ValueError(f"Pin differs: {path.name}")
    return raw


def paired_input(images,fits,WCS,np):
    sci,h = fits.getdata(BytesIO(images[0]),header=True,memmap=False)
    dq,dh = fits.getdata(BytesIO(images[1]),header=True,memmap=False)
    if sci.shape!=dq.shape or h["ORIGNAME"]!=dh["ORIGNAME"] or h["OBSJD"]!=dh["OBSJD"]:
        raise ValueError("Mask does not match exposure")
    wcs,dwcs = WCS(h).celestial,WCS(dh).celestial
    y,x = np.meshgrid(np.linspace(0,sci.shape[0]-1,3),np.linspace(0,sci.shape[1]-1,3),indexing="ij")
    err=wcs.pixel_to_world(x,y).separation(dwcs.pixel_to_world(x,y)).arcsec
    if not np.isfinite(err).all() or err.max()>.001:
        raise ValueError("Mask WCS differs")
    return sci,dq,h,wcs


def compare(poses, center, SkyCoord, np):
    available = [date for date in EXPOSURES if date in poses]
    if BRIGHT not in available or len(available)<2:
        return None
    fw = poses[BRIGHT][3]
    px,py = fw.world_to_pixel(SkyCoord(*center,unit="deg"))
    yy,xx=np.meshgrid(np.arange(-96,97,CELL),np.arange(-96,97,CELL),indexing="ij")
    coords=fw.pixel_to_world(xx.ravel()+px,yy.ravel()+py)
    profiles={}
    for exposure in available:
        sci,dq,h,wcs = poses[exposure]
        x,y=wcs.world_to_pixel(coords)
        values=np.full(len(x),np.nan)
        for i in np.flatnonzero(np.isfinite(x)&np.isfinite(y)):
            sx,sy=round(float(x[i])),round(float(y[i]))
            if not (8<=sx<=sci.shape[1]-8 and 8<=sy<=sci.shape[0]-8):
                continue
            roi=slice(sy-8,sy+8),slice(sx-8,sx+8)
            valid=np.isfinite(sci[roi])&(dq[roi]==0)
            if np.count_nonzero(valid)>=.8*CELL**2:
                values[i]=np.median(sci[roi][valid])
        moon = SkyCoord(h["MOONRA"],h["MOONDEC"],unit="deg")
        profiles[exposure] = (values,{"airmass":h["AIRMASS"],"moonAltitudeDeg":h["MOONALT"],
            "moonSeparationDeg":float(moon.separation(SkyCoord(*center,unit="deg")).deg),"sunAltitudeDeg":h["SUNALT"],
            "obsjd":h["OBSJD"],"validCellsBeforePairing":int(np.count_nonzero(np.isfinite(values)))})
    comparisons={}
    for other in available:
        if other==BRIGHT:
            continue
        a,b = profiles[BRIGHT][0],profiles[other][0]
        common=np.isfinite(a)&np.isfinite(b)
        if np.count_nonzero(common)<12 or np.any(b[common]<=0):
            comparisons[other] = {"qualified":False,"pairedCells":int(common.sum())}
            continue
        comparisons[other] = {"qualified":True,"pairedCells":int(common.sum()),
            "brightMinusOtherMedianPairedDn":float(np.median(a[common]-b[common])),
            "brightOverOtherMedianPairedRatio":float(np.median(a[common]/b[common])),
            "brightMedianDn":float(np.median(a[common])),"otherMedianDn":float(np.median(b[common]))}
    return dict(observed=available,missing=[day for day in EXPOSURES if day not in available],
                skyMetadata={day:profile[1] for day,profile in profiles.items()},comparisons=comparisons)


def main(science_root, candidate, acquisition_pin, runtime, output):
    sys.path.insert(0,str(runtime))
    from astropy.coordinates import SkyCoord
    from astropy.io import fits
    from astropy.wcs import FITSFixedWarning,WCS
    import numpy as np
    if np.__version__!="2.3.5":
        raise ValueError("Scientific runtime differs")
    warnings.filterwarnings("ignore",category=FITSFixedWarning)
    plan=json.loads(read(candidate/"piano-controlli.json",PLAN))
    local=candidate/"ritagli"
    acquisition=json.loads(read(local/"acquisizione.json",acquisition_pin))
    if acquisition["planSha256"]!=PLAN:
        raise ValueError("Acquisition belongs to another plan")
    data={}
    for row in acquisition["cutouts"]:
        if "name" in row:
            data.setdefault(row["ccd"],{}).setdefault(row["exposure"],{})[row["role"]]=row
    original = {}
    for row in json.loads(read(science_root/"acquisizione-v3.json",SCIENCE))["inputs"]:
        if row["field"]=="M20":
            original.setdefault(row["referenceId"],{})[row["role"]]=row
    target={}
    for exposure,pair in original.items():
        target[exposure]=paired_input([read(science_root/"ritagli"/pair[role]["path"],pair[role]["sha256"],pair[role]["bytes"])
                                       for role in ("science","mask")],fits,WCS,np)
    center=[269.84143817285417,-24.684923925066354]
    results={"8":compare(target,center,SkyCoord,np)}
    for item in plan["selected"]:
        ccd=item["ccd"]
        poses={}
        for exposure,pair in data.get(ccd,{}).items():
            if set(pair)=={"sciimg","mskimg"}:
                pose=paired_input([read(local/pair[role]["name"],pair[role]["sha256"],pair[role]["bytes"])
                                   for role in ("sciimg","mskimg")],fits,WCS,np)
                if abs(pose[2]["OBSJD"]-target[exposure][2]["OBSJD"])>1e-8:
                    raise ValueError("Control is not simultaneous with target")
                poses[exposure]=pose
        results[str(ccd)]={"maximumSeparationDeg":item["maximumSeparationFromTargetDeg"],
                           "usable":sorted(poses),"test":compare(poses,item["cutoutCenter"],SkyCoord,np)}
    report=dict(schema="BKL046_ZTF_SIMULTANEOUS_SKY_BACKGROUND_SCREEN_V1",acquisitionSha256=acquisition_pin,
                selectedPlanSha256=PLAN,primaryExposure=BRIGHT,results=results,causalAttributionEstablished=False,
                scientificClosures=0,nativeExecutions=0)
    with output.open("x", encoding="utf-8", newline="\n") as writer:
        json.dump(report,writer,sort_keys=True,indent=2)
        writer.write("\n")


if __name__=="__main__":
    main(Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3],Path(sys.argv[4]),Path(sys.argv[5]))
