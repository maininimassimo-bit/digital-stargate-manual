"""Build fixed-coordinate FITS inputs, preserving AIP rows and using a synthetic TAN imprint."""
from hashlib import file_digest
import json
from pathlib import Path
import sys

source, runtime, work=map(Path,sys.argv[1:])
sys.path.insert(0,str(runtime))
import numpy as np
from astropy.io import fits
from astropy.wcs import WCS

with source.open("rb") as f:
    got=file_digest(f,"sha256").hexdigest()
if got!="8eeb40f445d09f8b512055d5ac08e15f1405e20d1ccaee1cb9d1b29c9f1c537c":
    raise ValueError("AIP reference differs")

scale=0.2/3600
first=6563.73876953125
step=1.25
core=10
guard=3
last=first+(core-1)*step
axes=(113,21,core+2*guard)
wcs=WCS(naxis=3)
wcs.wcs.ctype=["RA---TAN","DEC--TAN","AWAV"]
wcs.wcs.cunit=["deg","deg","Angstrom"]
wcs.wcs.crval=[80.,0.,first]
wcs.wcs.crpix=[57.,11.,float(guard+1)]
wcs.wcs.cd=np.diag([-scale,scale,step])
header=fits.Header()
for i in range(3):
    header[f"CTYPE{i+1}"]=wcs.wcs.ctype[i]
    header[f"CUNIT{i+1}"]=("deg","deg","Angstrom")[i]
    header[f"CRVAL{i+1}"]=wcs.wcs.crval[i].item()
    header[f"CRPIX{i+1}"]=wcs.wcs.crpix[i].item()
    for j in range(3):
        header[f"CD{i+1}_{j+1}"]=wcs.wcs.cd[i,j].item()
fits.PrimaryHDU(np.zeros(axes[::-1],dtype=np.uint8),header).writeto(work/"wcs.fits")
runs={"reference":8.0,"kernel":1.875,"complete":3.125,"unpadded":0.0}
counts={}
with fits.open(source,memmap=True) as f:
    t=f[1].data
    near=(t["lambda"]>=first-8)&(t["lambda"]<=last+8)
    ra,dec=wcs.celestial.all_pix2world(t["xpos"][near]+56,t["ypos"][near]+10,0)
    wave=np.array(t["lambda"][near],dtype=np.float32)
    original={key:t[key][near] for key in ("data","stat","origin","dq")}
    for name,pad in runs.items():
        keep=(wave>=first-pad)&(wave<=last+pad)
        columns={"xpos":ra[keep]-80.,"ypos":dec[keep],"lambda":wave[keep]}
        columns.update({k:v[keep] for k,v in original.items()})
        h=f[0].header.copy()
        for key in tuple(h):
            if key in {"CTYPE3","CUNIT3","CRVAL3","CRPIX3","CDELT3","CROTA3","WCSAXES"} or (
                key.startswith(("CD","PC")) and (key[2:4] == "3_" or key.endswith("_3"))
            ):
                del h[key]
        for key in ("CTYPE1","CTYPE2","CUNIT1","CUNIT2","CRVAL1","CRVAL2",
                    "CRPIX1","CRPIX2","CD1_1","CD1_2","CD2_1","CD2_2"):
            h[key]=header[key]
        h["RA"],h["DEC"]=80.,0.
        h["EXPTIME"]=1.
        h["HIERARCH ESO INS DROT MODE"]="SKY"
        h["HIERARCH ESO INS DROT POSANG"]=0.
        h["HIERARCH ESO DRS MUSE PIXTABLE WCS"]="positioned (final)"
        for coord,key in (("X","xpos"),("Y","ypos"),("LAMBDA","lambda")):
            h[f"HIERARCH ESO DRS MUSE PIXTABLE LIMITS {coord} LOW"]=float(columns[key].min())
            h[f"HIERARCH ESO DRS MUSE PIXTABLE LIMITS {coord} HIGH"]=float(columns[key].max())
        hdus=[fits.PrimaryHDU(header=h)]
        for k,v in columns.items():
            bunit={"xpos":"deg","ypos":"deg","lambda":"Angstrom","data":"count","stat":"count**2"}.get(k)
            ext=fits.ImageHDU(np.asarray(v,dtype=np.int32 if k in {"dq","origin"} else np.float32).reshape(-1,1),name=k)
            ext.header["EXTNAME"]=k
            if bunit: ext.header["BUNIT"]=bunit
            hdus.append(ext)
        fits.HDUList(hdus).writeto(work/f"{name}.fits")
        counts[name]=int(keep.sum())
report={"rows":counts,"marginAngstrom":runs,"corePlanesZeroBased":list(range(guard,guard+core)),
        "referenceFixtureSha256":got,"syntheticTAN":True,"stepAngstrom":step,"gridShapeZYX":list(axes[::-1])}
(work/"inputs.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n",encoding="utf-8")
