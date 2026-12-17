from hashlib import file_digest
import json
from pathlib import Path
import sys
import warnings

root, packages = map(Path, sys.argv[1:])
sys.path.insert(0,str(packages))
import astropy
from astropy.io import fits
from astropy.wcs import FITSFixedWarning, WCS
import numpy as np

warnings.filterwarnings("ignore", category=FITSFixedWarning)
manifest = json.loads((root/"fits-manifest.json").read_bytes())
files = {}
chips = {}
grid_side = 100
for r in manifest:
    file = root / r["file"]
    with file.open("rb") as source:
        if file_digest(source, "sha256").hexdigest() != r["sha256"]:
            raise ValueError(f"{r['root']} digest mismatch")
    with fits.open(file, memmap=False) as image:
        if image[0].header["ROOTNAME"].lower() != r["root"] or int(image[0].header["CCDGAIN"]) != 2:
            raise ValueError(f"{r['root']} identity mismatch")
        survey = []
        dq_reports = []
        for version in (1,2):
            sci = image["SCI",version]
            header = sci.header
            nx,ny = header["NAXIS1"],header["NAXIS2"]
            wcs = WCS(header, fobj=image, relax=True)
            px,py = np.meshgrid((np.arange(grid_side)+0.5)*nx/grid_side-0.5,
                                (np.arange(grid_side)+0.5)*ny/grid_side-0.5)
            sky = wcs.all_pix2world(px.ravel(),py.ravel(),0)
            dq = image["DQ",version].data.astype(np.uint16,copy=False)
            raw = {str(bit):int(np.count_nonzero(dq&bit)) for bit in (256,2048,4096)}
            dq_reports.append({"extensionVersion":version,"ccdChip":int(header["CCDCHIP"]),
                               "pixels":int(dq.size),"flags":raw,
                               "fullWellOnly":int(np.count_nonzero(dq==256)),
                               "fullWellWith4096":int(np.count_nonzero((dq&4352)==4352))})
            survey.append((wcs.deepcopy(),nx,ny,sky))
        files[r["root"]] = {"exposureSeconds":float(image[0].header["EXPTIME"]),
                             "orientationDegrees":float(image["SCI",1].header["ORIENTAT"]),
                             "dq":dq_reports}
        chips[r["root"]] = survey

def overlap(source,target):
    per_chip=[]
    for _,_,_,sky in chips[source]:
        inside=np.zeros(grid_side**2,dtype=bool)
        for wcs,nx,ny,_ in chips[target]:
            x,y = wcs.all_world2pix(*sky,0,quiet=True,maxiter=30,tolerance=1e-5)
            candidate=np.isfinite(x)&np.isfinite(y)&(x>=-.5)&(y>=-.5)&(x<nx-.5)&(y<ny-.5)
            ii=np.flatnonzero(candidate)
            back_ra,back_dec = wcs.all_pix2world(x[ii],y[ii],0)
            delta_ra=(back_ra-sky[0][ii]+180)%360-180
            dist=np.hypot(delta_ra*np.cos(np.deg2rad(sky[1][ii])), back_dec-sky[1][ii])*3600
            inside[ii] |= dist<0.005
        per_chip.append(int(np.count_nonzero(inside)))
    return {"from":source,"to":target,"samplesPerChip":grid_side**2,"insidePerChip":per_chip,
            "detectorGridFraction":sum(per_chip)/(2*grid_side**2)}

ids=("j6mf01b0q","j6mf01b1q","j6mf95l3q","j6mf95l4q")
overlaps=[overlap(a,b) for i,a in enumerate(ids) for b in ids[i+1:]] + [
          overlap(b,a) for i,a in enumerate(ids) for b in ids[i+1:]]
report={"proposal":9433,"astropyVersion":astropy.__version__,"numpyVersion":np.__version__,
        "detectorGridSide":grid_side,"roundTripArcsecMaximum":0.005,
        "inputManifestSha256":file_digest((root/"fits-manifest.json").open("rb"),"sha256").hexdigest(),
        "files":files,"directionalOverlaps":overlaps,"scientificClosures":0,
        "scope":"Two-chip detector grid coverage and whole-frame DQ counts. No source matching or flux measured."}
(root/"geometry-dq.json").write_text(json.dumps(report,indent=2,sort_keys=True),encoding="utf-8")
print(json.dumps({"crossShort":overlap(ids[0],ids[2]),"reverse":overlap(ids[2],ids[0]),
                  "fullWellFlags":{key:sum(chip["flags"]["256"] for chip in value["dq"]) for key,value in files.items()}}))