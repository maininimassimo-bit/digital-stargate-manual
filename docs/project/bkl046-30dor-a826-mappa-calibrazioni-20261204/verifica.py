"""Verify recovered 2014 calibration content and compare adjacent public recipe sources."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
import tarfile
import warnings

out, root, runtime=map(Path,sys.argv[1:])
sys.path.insert(0,str(runtime))
import numpy as np
from astropy.io import fits
from astropy.wcs import WCS,FITSFixedWarning

work=Path(__file__).parent
manifest_pin="3025f88bfc3a35f1007b79944d546cc7638c9a3ef65358cc48f27d5da8ed294e"
raw_pin="3c2f34e1c4465b6d75f3b1ebde34932946fffc910320ba882c8488ee72b19406"
kits={
    "1.6":("6c4715cd3e3a1a9986a319a256ccbbdb0d992931c8ada342c1de40635bed44d6",2352086371,77813815),
    "1.6.2":("a4e3ad0074d4487e65631b539ae64efc950aab7a881b79f0ee8e97e6e7802a4a",3782249942,79514485),
}
def checked(path,pin):
    content=path.read_bytes()
    if sha256(content).hexdigest()!=pin:
        raise ValueError(f"Pin differs: {path.name}")
    return content

recovery=json.loads(checked(work/"riscontro.json",manifest_pin))
with warnings.catch_warnings():
    warnings.simplefilter("ignore",FITSFixedWarning)
    for n in recovery["archiveSuggested"]:
        record=recovery["archiveSuggested"][n]
        fits_header=fits.getheader(BytesIO(checked(work/(n+"-calselector.fits"),record["sha256"])))
        if not record["originalNameMatches"] or fits_header["ORIGFILE"]!=recovery["originalCategories"][n]:
            raise ValueError("Archived candidate does not bind to original pipeline filename")
    key="ASTROMETRY_WCS"
    astrom=[]
    for which,records in (("calselector",recovery["archiveSuggested"]),("legacy",recovery["legacyBundle"]["members"])):
        buf=checked(work/(key+"-"+which+".fits"),records[key]["sha256"])
        astrom.append(WCS(fits.getheader(BytesIO(buf)),naxis=2))
    if dict(astrom[0].to_header(relax=True))!=dict(astrom[1].to_header(relax=True)):
        raise ValueError("Published historical WCS differs from the CalSelector reconstruction")
    grid=np.array([(-150,-150),(-150,150),(0,0),(150,-150),(150,150)])
    if not np.array_equal(astrom[0].all_pix2world(grid,0),astrom[1].all_pix2world(grid,0)):
        raise ValueError("Astrometric coordinate test differs")
key="GEOMETRY_TABLE"
geo=[]
for which,records in (("calselector",recovery["archiveSuggested"]),("legacy",recovery["legacyBundle"]["members"])):
    buf=checked(work/(key+"-"+which+".fits"),records[key]["sha256"])
    with fits.open(BytesIO(buf),memmap=False) as file:
        geo.append({name:file[1].data[name].copy() for name in file[1].columns.names})
if set(geo[0])!=set(geo[1]) or any(not np.array_equal(geo[0][name],geo[1][name],equal_nan=True) for name in geo[0]):
    raise ValueError("Published historical geometry differs from CalSelector")
fields, counts=np.unique(geo[0]["SubField"],return_counts=True)
if not np.array_equal(fields,np.arange(1,25)) or not np.all(counts==48):
    raise ValueError("Original slice table is incomplete")
raw_dir=root/"BKL046-30Dor-A826-grezzi-IFU24-20261204"
raw=json.loads(checked(raw_dir/"acquisizione.json",raw_pin))
orientation=[]
for row in raw["detectorFiles"]:
    path=raw_dir/row["name"]
    h=fits.getheader(path)
    if h["ARCFILE"].split(".fits")[0]!=row["id"] or path.stat().st_size!=row["bytes"]:
        raise ValueError("Raw header provenance differs")
    values=("ESO ADA POSANG","ESO INS DROT POSANG","ESO INS DROT MODE","ESO INS DROT RA","ESO INS DROT DEC")
    orientation.append(dict(id=row["id"],values={k:h[k] for k in values}))

needed=("muse_pixtable.c","muse_geometry.c","muse_wavecal.c","muse_scibasic.c",
        "muse_astrometry.c","muse_scipost.c","muse_wcs.c","muse_dar.c")
source={}
for version,(digest,checksum,size) in kits.items():
    leaf=f"muse-kit-{version}.tar.gz"
    data=checked(work/leaf,digest)
    if len(data)!=size or (work/(leaf+".cksum")).read_text().split()[:2]!=[str(checksum),str(size)]:
        raise ValueError("ESO media size or declared checksum differs")
    with tarfile.open(fileobj=BytesIO(data),mode="r:gz") as outer:
        inner=outer.extractfile(f"muse-kit-{version}/muse-{version}.tar.gz").read()
    chosen={}
    version_dir=work/"recipe-reference"/version
    version_dir.mkdir(parents=True,exist_ok=True)
    with tarfile.open(fileobj=BytesIO(inner),mode="r:gz") as tar:
        for member in tar.getmembers():
            name=Path(member.name).name
            if name not in needed or not member.isfile():
                continue
            if name in chosen or member.size>3_000_000:
                raise ValueError("Source member ambiguous or unexpectedly large")
            content=tar.extractfile(member).read()
            chosen[name]=sha256(content).hexdigest()
            target=version_dir/name
            if target.exists():
                if target.read_bytes()!=content:
                    raise ValueError("Archived source member differs")
            else:
                with target.open("xb") as file:
                    file.write(content)
    if set(chosen)!=set(needed):
        raise ValueError("Source selection incomplete")
    source[version]=chosen

result=dict(schema="BKL046_30DOR_ORIGINAL_CALIBRATION_CONTENT_V1",acquisitionReportSha256=manifest_pin,
            originalNameMatches=sorted(recovery["originalCategories"]),historicalGeometryEqual=True,
            slices=int(len(geo[0]["SubField"])),geometryColumns=len(geo[0]),historicalWcsEqual=True,
            wcsGridPoints=len(grid),rawOrientation=orientation,adjacentKitSourceSha256=source,
            unchangedSelectedFiles=[name for name in needed if source["1.6"][name]==source["1.6.2"][name]],
            exactRecipe161Recovered=False,detectorToSkyMappingValidated=False,nativeExecutions=0,scientificClosures=0)
with out.open("x",encoding="utf-8",newline="\n") as f:
    print(json.dumps(result,indent=2,sort_keys=True,allow_nan=False),file=f)
