"""Measure WFI local trace diagnostics at astrometrically predicted detector positions."""
import json
from hashlib import sha256
from pathlib import Path
import sys

from astropy.io import fits
import numpy as np


POSES = (
    "riscontro-tracce-lmc7b.json",
    "riscontro-tracce-lmc4b.json",
    "riscontro-angolo-lmc4-prima.json",
    "riscontro-angolo-lmc4-seconda.json",
)


def indicator(data, x, y, half_width, half_height):
    lo,hi=x-half_width,x+half_width+1
    core=data[y-half_height:y+half_height+1,lo:hi].astype(float)
    up=data[y-12:y-7,lo:hi].astype(float)
    down=data[y+8:y+13,lo:hi].astype(float)
    if core.shape!=(2*half_height+1,2*half_width+1) or up.shape!=down.shape or up.shape[0]!=5:
        raise ValueError("Aperture or sidebands outside the FITS raster")
    profile=(core-np.median(np.concatenate([up,down]),axis=0)).sum(axis=0)
    return float(profile.sum()),profile.tolist(),int(np.sum(core>=65000))


def main():
    directory, output = map(Path,sys.argv[1:])
    geometry=json.loads((directory/"riscontro-geometria-wfi.json").read_bytes())["frames"]
    digests={row["id"]:row["expandedSha256"] for row in geometry}
    report=[]
    for name in POSES:
        plate=(directory/name).read_bytes()
        meta=json.loads(plate)
        reg=meta["registration"]
        if reg["status"]!="TRACE_CENTER_PLATE_MATCH" or len(reg["source617ChipCandidates"])!=1:
            raise ValueError(f"{name}: source not uniquely within an accepted chip region")
        pos,=reg["source617ChipCandidates"]
        p=directory/(meta["archiveId"].replace(":","-")+".fits")
        with p.open("rb") as f:
            if __import__("hashlib").file_digest(f,"sha256").hexdigest()!=digests[meta["archiveId"]]:
                raise ValueError("Expanded input FITS changed")
        with fits.open(p,memmap=True,do_not_scale_image_data=True) as images:
            im=images[pos["chip"]]
            h=im.header
            data=im.data.astype(np.float32)*h.get("BSCALE",1)+h.get("BZERO",0)
        x,y=map(round,pos["pixelZeroOrigin"])
        results=[]
        for w in (8,12,16):
            for ht in (2,3):
                net, profile, saturated=indicator(data,x,y,w,ht)
                controls=[indicator(data,x+dx,y+dy,w,ht)[0]
                          for dx in (-38,0,38) for dy in (-60,-43,-26,26,43,60)]
                rank=(1+sum(c>=net for c in controls))/(1+len(controls))
                results.append(dict(halfWidth=w,halfHeight=ht,netRawAdu=net,profileRawAdu=profile,
                                    saturatedPixels=saturated,offsetControlNets=controls,upperTailRank=rank))
        report.append(dict(id=meta["archiveId"],chip=pos["chip"],xyZeroOrigin=pos["pixelZeroOrigin"],
                           plateSha256=sha256(plate).hexdigest(),measurements=results))
    result=dict(schema="BKL046_NGC1850_WFI_FORCED_TRACE_DIAGNOSTIC_V1",
                wavelengthCalibrated=False,contaminationConstrained=False,lineIdentified=False,
                independentSpectrumQualified=False,poses=report)
    with output.open("x",encoding="utf-8",newline="\n") as f:
        json.dump(result,f,indent=2,allow_nan=False)
        f.write("\n")


if __name__=="__main__":
    main()
