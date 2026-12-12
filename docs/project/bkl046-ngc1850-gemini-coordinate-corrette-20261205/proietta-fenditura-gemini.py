"""Project Gaia 617 onto the nominal slits using six real GMOS header sets."""
from hashlib import sha256
import json
from math import hypot
from pathlib import Path
import statistics
import sys

root,runtime,out=map(Path,sys.argv[1:])
sys.path.insert(0,str(runtime))
from astropy.coordinates import SkyCoord
from astropy.io.fits import Header

target=SkyCoord(77.168554053,-68.765457977,unit="deg")
observed=json.loads((root/"gemini-intestazioni-passo-20241228.json").read_bytes())
results=[]
for name, record in sorted(observed.items()):
    blob=(root/(name+".header-refined")).read_bytes()
    if record["status"]!=200 or sha256(blob).hexdigest()!=record["sha256"]:
        raise ValueError(f"{name}: unverified header response")
    pending=[]
    headers=[]
    for line in blob.decode("ascii").splitlines():
        if line.strip():
            pending.append(line)
        if line[:8].strip()=="END":
            headers.append(Header.fromstring("\n".join(pending),sep="\n"))
            pending=[]
    primary=headers.pop(0)
    if (primary["OBJECT"],primary["MASKNAME"],primary["OBSTYPE"],primary["GRATING"])!=(
        "NGC 1850","2.0arcsec","OBJECT","B600+_G5323"
    ):
        raise ValueError(f"{name}: different mask or target")
    projection=[]
    for h in headers:
        if h.get("CTYPE1")!="RA---TAN" or h.get("CTYPE2")!="DEC--TAN":
            continue
        coords=SkyCoord(h["CRVAL1"],h["CRVAL2"],unit="deg")
        east,north=coords.spherical_offsets_to(target)
        vx,vy=h["CD1_2"],h["CD2_2"]
        length=hypot(vx,vy)
        cross=(east.arcsec*vy-north.arcsec*vx)/length
        along=(east.arcsec*vx+north.arcsec*vy)/length
        projection.append((float(cross),float(along)))
    if len(projection)!=12:
        raise ValueError(f"{name}: unexpected CCD WCS coverage")
    cross=statistics.median(c for c,_ in projection)
    along=statistics.median(y for _,y in projection)
    results.append({
        "file":name,"dataset":primary["DATALAB"],"gratingCentralNm":primary["CENTWAVE"],
        "nominalSlitWidthArcsec":2.0,"instrumentPaDeg":primary["PA"],
        "pOffsetArcsec":primary["POFFSET"],"qOffsetArcsec":primary["QOFFSET"],
        "nominalCrossSlitArcsec":cross,"nominalAlongSlitArcsec":along,
        "maxAmplifierProjectionDifferenceArcsec":max(hypot(c-cross,y-along) for c,y in projection),
        "nominalSlitIntersects":abs(cross)<1,"headerSha256":record["sha256"],
    })
report={
    "schema":"BKL046_GMOS_NGC1850_NOMINAL_SLIT_PROJECTION_V1",
    "gaiaSource":"4661271076597871488","targetIcrsDegrees":[77.168554053,-68.765457977],
    "observations":results,"astrometricSlitTraceFromPixelsMeasured":False,
    "wavelengthSolutionFromArcsVerified":False,"independentRedSpectrumOfTargetVerified":False,
}
with out.open("x", encoding="utf-8",newline="\n") as file:
    json.dump(report,file,sort_keys=True,indent=2)
    file.write("\n")