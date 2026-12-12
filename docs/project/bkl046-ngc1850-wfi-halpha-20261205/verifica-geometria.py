from hashlib import sha256
import json
from pathlib import Path
import sys
from unlzw3 import unlzw
from astropy.io import fits

root=Path(sys.argv[1])
rows=json.loads((root/"riscontro-programma.json").read_bytes())["candidates"]
files=[]
for item in rows:
 ident=item["id"]
 p=root/(ident.replace(":","-")+".fits.Z")
 wire=p.read_bytes()
 if sha256(wire).hexdigest()!=item["wireSha256"]:
  raise ValueError(f"{ident}: original bytes differ")
 f=p.with_suffix("")
 if f.exists():
  raw=f.read_bytes()
  if ident!="WFI.2002-09-25T06:07:05.435" or sha256(raw).hexdigest()!="4dd20156222dd5f7d8a9dfa4ef1ba11c0cab4410c144bda8dfe68254aee69c13":
   raise ValueError(f"{ident}: expanded image unverified")
 else:
  raw=unlzw(wire)
  with f.open("xb") as out:out.write(raw)
 digest=sha256(raw).hexdigest()
 with fits.open(f,memmap=True) as images:
  images.verify("exception")
  h=images[0].header
  if len(images)!=9 or h["ARCFILE"]!=ident+".fits" or h["ESO INS GRIS1 NAME"]!="ERE/50":
   raise ValueError(f"{ident}: wrong mosaic identity")
  chips=[]
  for im in images[1:]:
   hh=im.header
   keys=("EXTNAME","NAXIS1","NAXIS2","CTYPE1","CTYPE2","CRPIX1","CRPIX2","CRVAL1",
         "CRVAL2","CDELT1","CDELT2","DATASEC","TRIMSEC","BIASSEC")
   chips.append({k:hh[k] for k in keys if k in hh})
  info=images[-1].fileinfo()
  if info["datLoc"]+info["datSpan"] != len(raw):
   raise ValueError("Incomplete last FITS HDU")
  files.append(dict(id=ident,wireSha256=item["wireSha256"],expandedSha256=digest,expandedBytes=len(raw),
    archiveFilter=h["ESO INS FILT1 NAME"],exposure=h["EXPTIME"],detectorChips=chips,
    skyWcsInAnyScienceHdu=any(c.get("CTYPE1","").startswith("RA") for c in chips)))
 print(ident,digest,flush=True)
 del raw,wire
out=root/"riscontro-geometria-wfi.json"
with out.open("x",encoding="utf-8",newline="\n") as f:
 json.dump(dict(schema="BKL046_NGC1850_WFI_MOSAIC_GEOMETRY_V1",frames=files,
                astrometricCalibrationQualified=False),f,indent=2)
 f.write("\n")
