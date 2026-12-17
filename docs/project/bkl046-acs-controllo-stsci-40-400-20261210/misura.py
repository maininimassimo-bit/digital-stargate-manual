"""Replay a saturated-source control on the exposure pair published by STScI."""

from hashlib import file_digest,sha256
import json
from pathlib import Path
import sys


ROOT=Path(__file__).resolve().parent
PLAN="654c2899d86c1a3a20a24d531e40fa39f06d83ebc6e0dccec82f8ce8f26682cd"
PAM={1:"025d0f14433531e68eb855f478d3728b6ed4a345dbfd2afb71277140baa31f9c",
     2:"e372a9f1e4409531422b3679b58073967584244de46fcfc27b1a190bf6b005a3"}
CENTERS=((1711,225),(1205,238),(3159,312))


def verify(path,expected):
    with path.open("rb") as file:
        if file_digest(file,"sha256").hexdigest()!=expected:
            raise ValueError(f"{path.name} differs")


def exposure(raw,name,seconds,pins):
    leaf=name+"_flc.fits"
    verify(raw/leaf,pins[leaf])
    with fits.open(raw/leaf,memmap=False) as image:
        hdu=image["SCI",1]
        hdr=image[0].header
        if (hdr["ROOTNAME"],hdr["EXPTIME"],hdr["PROPOSID"],hdr["INSTRUME"],hdr["DETECTOR"],hdr["FILTER1"],
            hdr["FILTER2"],hdu.header["BUNIT"].strip().upper())!=(name,seconds,14949,"ACS","WFC","F606W","CLEAR2L","ELECTRONS"):
            raise ValueError("Unexpected observation identity")
        header={key:hdr.get(key) for key in ("ROOTNAME","EXPTIME","CCDGAIN","CCDAMP","DATE-OBS","PFLTFILE","CAL_VER","PCTECORR")}
        return hdu.data,image["DQ",1].data,WCS(hdu.header,image),hdu.header["CCDCHIP"],header


def flux(image,mask):
    if not mask.any() or not np.isfinite(image[mask]).all():
        raise ValueError("Invalid photometric mask")
    values=sigma_clip(image,sigma=3,maxiters=10)
    if values.count()<image.size//2:
        raise ValueError("Too few background pixels")
    sky=float(np.ma.median(values))
    return {"pixels":int(mask.sum()),"electrons":float(np.sum(image[mask].astype(float)-sky)),
            "backgroundElectronsPerPixel":sky}


def measure(short,long,pam,center):
    x,y=center
    r=100
    roi=np.s_[y-r:y+r,x-r:x+r]
    crop_long=long[0][roi]*pam[roi]
    crop_short=short[0][roi]*pam[roi]
    dq=long[1][roi]
    if dq.shape!=(200,200):
        raise ValueError("Cutout edge")
    yy,xx=np.ogrid[-r:r,-r:r]
    circle=(xx*xx+yy*yy)<=100
    mapped=short[2].all_world2pix(long[2].all_pix2world([center],0),0,quiet=True,maxiter=30,tolerance=1e-5)[0]
    if not np.isfinite(mapped).all():
        raise ValueError("Short WCS projection invalid")
    sx,sy=np.rint(mapped).astype(int)
    shifted=np.s_[sy-r:sy+r,sx-r:sx+r]
    shifted_short=short[0][shifted]*pam[shifted]
    if shifted_short.shape!=crop_short.shape:
        raise ValueError("Shifted short frame crossed cutout edge")
    measured={}
    for mode,saturated in (("disk-only",None),("exact-256",dq==256),("bit-256",(dq&256)!=0)):
        if saturated is None:
            custom=circle
            edge=False
        else:
            grown=binary_dilation(saturated,structure=np.ones((5,1),dtype=bool))
            labels,_=label(grown)
            center_label=labels[r,r]
            if center_label==0:
                measured[mode]={"status":"center-outside-component"}
                continue
            segment=labels==center_label
            edge=bool(segment[[0,-1],:].any() or segment[:,[0,-1]].any())
            custom=circle|segment
        short_flux,long_flux=flux(crop_short,custom),flux(crop_long,custom)
        shift_flux=flux(shifted_short,custom)
        if min(short_flux["electrons"],shift_flux["electrons"])<=0:
            raise ValueError("Nonpositive short-exposure flux")
        short_flags=short[1][roi][custom]
        measured[mode]={"status":"diagnostic-counts","short":short_flux,"long":long_flux,
                        "apertureTouchesCutoutEdge":edge,
                        "shortSaturatedPixels":int(np.count_nonzero(short_flags&256)),
                        "ratioLongToShort":long_flux["electrons"]/short_flux["electrons"],
                        "shortShiftedToRoundedWcs":shift_flux,
                        "ratioLongToShortShifted":long_flux["electrons"]/shift_flux["electrons"]}
    return {"centerLongXY":list(center),"centerShortXYFromWcs":mapped.tolist(),
            "wcsDisplacementPixels":float(np.linalg.norm(mapped-center)),"measurements":measured}


if __name__=="__main__":
    raw,pam_dir,runtime,scipy,output=map(Path,sys.argv[1:])
    sys.path[:0]=[str(runtime),str(scipy)]
    import numpy as np
    from astropy.io import fits
    from astropy.stats import sigma_clip
    from astropy.wcs import WCS
    from scipy.ndimage import binary_dilation,label

    if sha256((ROOT/"PROTOCOLLO.md").read_bytes()).hexdigest()!=PLAN:
        raise ValueError("Protocol differs")
    pins=json.loads((ROOT/"impronte.json").read_bytes())
    short=exposure(raw,"jdg302ctq",40,pins)
    long=exposure(raw,"jdg301c4q",400,pins)
    if long[3]!=short[3]:
        raise ValueError("Chip selection changed")
    pam_path=pam_dir/f"wfc{long[3]}_newpam.fits"
    verify(pam_path,PAM[long[3]])
    pam=fits.getdata(pam_path,0)
    rows=[measure(short,long,pam,center) for center in CENTERS]
    report={"schema":"BKL046_ACS_STSCI_40_400_CONTROL_V1","protocolSha256":PLAN,"fits":pins,"ccdChip":long[3],
            "pamSha256":PAM[long[3]],"shortHeaders":short[4],"longHeaders":long[4],"rows":rows,
            "productReductionIsIdenticalToNotebook":False,"go9433LinearityValidated":False,
            "nativeExecutions":0,"scientificClosures":0}
    with output.open("x",encoding="utf-8",newline="\n") as file:
        json.dump(report,file,indent=2,sort_keys=True,allow_nan=False)
        file.write("\n")
    for row in rows:
        print(row["centerLongXY"],row["wcsDisplacementPixels"],
              {key:value.get("ratioLongToShort") for key,value in row["measurements"].items()})
