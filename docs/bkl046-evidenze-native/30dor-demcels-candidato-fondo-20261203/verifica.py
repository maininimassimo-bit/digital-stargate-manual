from hashlib import file_digest
from pathlib import Path
import json
import sys
sys.path.insert(0,"O:/BKL046-ACS-WFC-runtime-7.2.0")
import numpy as np
from astropy.io import fits
from astropy.wcs import WCS

ref, hst = map(Path, sys.argv[1:])

def pin(folder, row, name):
    file=folder/row[name]
    assert file.stat().st_size==row["bytes"]
    with file.open("rb") as stream:
        assert file_digest(stream,"sha256").hexdigest()==row["sha256"]
    return file

refs=[]
for row in json.loads((ref/"ingressi.json").read_bytes())["assets"]:
    with fits.open(pin(ref,row,"name"),memmap=True) as hdus:
        assert len(hdus)==1 and hdus[0].header["FILTER"].startswith("N662")
        header=hdus[0].header
        refs.append((row["tile"],WCS(header).celestial,hdus[0].data.copy(),
                     {key:header.get(key) for key in ("BUNIT","EXPTIME","MAGZERO","PHOTZP","FILTER","FWHM")}))
coverage=[]
for row in json.loads((hst/"ingressi.json").read_bytes()):
    with fits.open(pin(hst,row,"file"),memmap=True) as hdus:
        assert hdus[0].header["FILTER"]=="F656N" and hdus[0].header["PROPOSID"]==11360
        science=[ext for ext in hdus if ext.name=="SCI" and ext.header["CCDCHIP"]==2]
        assert len(science)==1
        hdr=science[0].header
        y,x=np.meshgrid(np.linspace(0.5,hdr["NAXIS2"]-1.5,16),
                        np.linspace(0.5,hdr["NAXIS1"]-1.5,16))
        sky=WCS(hdr, hdus).celestial.pixel_to_world(x.ravel(),y.ravel())
        success={}
        valid_maps=[]
        for tile,wcs,pixels,metadata in refs:
            dx,dy=wcs.world_to_pixel(sky)
            finite=np.isfinite(dx)&np.isfinite(dy)
            xx=np.rint(np.where(finite,dx,-1)).astype(int)
            yy=np.rint(np.where(finite,dy,-1)).astype(int)
            inside=finite&(xx>=0)&(xx<pixels.shape[1])&(yy>=0)&(yy<pixels.shape[0])
            hit=inside.copy()
            hit[inside]=np.isfinite(pixels[yy[inside],xx[inside]])
            values=pixels[yy[hit],xx[hit]]
            success[tile]=dict(insideCount=int(inside.sum()),finiteCount=int(hit.sum()),
                               nonzeroCount=int(np.count_nonzero(values)))
            valid_maps.append(hit)
        coverage.append(dict(hstId=row["root"],samples=256,tiles=success,
                             twoTileFiniteSamples=int((valid_maps[0]&valid_maps[1]).sum())))
assert any(row["twoTileFiniteSamples"]>0 for row in coverage)
print(json.dumps(dict(schema="BKL046_30DOR_DEMCELS_REFERENCE_FEASIBILITY_V1",
                      cutoutMetadata={tile:meta for tile,_,_,meta in refs}, rows=coverage,
                      hstSciencePixelsExamined=False, nominalCelestialCoverageOnly=True,
                      absolutePhotometryQualified=False, nativeExecutions=0, scientificClosures=0),indent=2,allow_nan=False))
