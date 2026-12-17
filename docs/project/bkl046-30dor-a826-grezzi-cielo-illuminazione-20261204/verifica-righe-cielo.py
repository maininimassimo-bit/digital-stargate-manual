"""Check whether known night-sky lines coincide with the frozen A826 channel."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import re
import sys

root, runtime, output = map(Path,sys.argv[1:])
sys.path.insert(0,str(runtime))
import numpy as np
from astropy.io import fits

cat_pin="ef92a7c8373689c29ec77e88d28d5a7c5e8d3dac3702a4414786f3521f9f5f9b"
path=root/"BKL046-30Dor-A826-tabelle-effettive-ESO-20261204"/"M.MUSE.2023-07-03T08-28-46.633.fits"
blob=path.read_bytes()
if sha256(blob).hexdigest()!=cat_pin:
    raise ValueError("Exact sky catalog differs")
log_pin="c2caec4efa2dd221b70891f1b3b0bd3e234b4c96b74d2f5f64e62d29a75a1b39"
log=(root/"BKL046-30Dor-A826-origine-e-archivio-20261204"/"pipeline-A826.log").read_bytes()
if sha256(log).hexdigest()!=log_pin:
    raise ValueError("Historical reduction log differs")
velocities = [float(v) for v in re.findall(r"Correcting data for barycentric radial velocity of ([-.\d]+) km/s",log.decode())]
if velocities!=[-.74]*4:
    raise ValueError("Expected identical barycentric corrections")

reference=root/"BKL046-30Dor-MUSE-cubo-ESO-20261203"/"ADP.2016-07-14T14-17-17.826.fits"
h=fits.getheader(reference,"DATA")
h_pin=sha256(h.tostring().encode("ascii")).hexdigest()
prior=root/"BKL046-30Dor-A826-proiezione-IFU24-20261204"/"riscontro.json"
prior_data=prior.read_bytes()
prior_pin="0fee8aa9f97cdaf53d13e28d86b5679d877fa2c7659fc271166e3d1a5077cfa8"
if sha256(prior_data).hexdigest()!=prior_pin or h_pin!=json.loads(prior_data)["referenceDataHeaderSha256"]:
    raise ValueError("Frozen DATA WCS changed")
if h["CTYPE3"]!="AWAV" or h["CUNIT3"]!="Angstrom" or h["CD3_3"]!=1.25:
    raise ValueError("Expected linear air wavelength axis")
axis=h["CRVAL3"]+(np.arange(h["NAXIS3"])+1-h["CRPIX3"])*h["CD3_3"]
idx=int(np.argmin(abs(axis-6568.74)))
channel=float(axis[idx])
with fits.open(BytesIO(blob)) as hdus:
    if hdus[0].header["ORIGFILE"]!="MU_GSKL_140101A_sky_lines.fits":
        raise ValueError("Original calibration identity differs")
    tab=hdus["LINES"].data.copy()
wave=tab["lambda"].astype(float)
f=tab["flux"].astype(float)
quality=(tab["dq"]==0)&np.isfinite(wave)&np.isfinite(f)&(f>=0)
windows=[]
for half in (.2,.625,1.25,2.5,6.):
    selected=np.flatnonzero(quality&(abs(wave-channel)<=half))
    lines=[dict(name=tab["name"][j].strip(),group=int(tab["group"][j]),airAngstrom=float(wave[j]),
                offsetAngstrom=float(wave[j]-channel),catalogFlux=float(f[j])) for j in selected]
    windows.append(dict(halfWidthAngstrom=half,lines=lines,catalogFluxSum=float(f[selected].sum())))
if len(windows[1]["lines"])!=2 or any(not row["name"].startswith("OH") for row in windows[1]["lines"]):
    raise ValueError("Nearest skyline identification differs")
r=windows[1]["catalogFluxSum"]/windows[-1]["catalogFluxSum"]
offsets=[abs(row["offsetAngstrom"]) for row in windows[1]["lines"]]
correction_bound=abs(channel*velocities[0]/299792.458)
report=dict(schema="BKL046_A826_SKY_CATALOG_CHANNEL_COINCIDENCE_V1",
            catalogSha256=cat_pin,logSha256=log_pin,nominalProjectionSha256=prior_pin,
            referenceDataHeaderSha256=h_pin,channelCenterAngstrom=channel,channelIndexZeroBased=idx,
            channelWidthAngstrom=h["CD3_3"],windows=windows,nearestPairFractionOfCatalogFluxWithin6Angstrom=r,
            maximumPairOffsetWithEitherBarycentricSignAngstrom=max(offsets)+correction_bound,
            catalogFluxRepresentsActualSkyObservation=False,actualSkySubtractionResidualMeasured=False,
            astrophysicalOrInstrumentalCauseAssigned=False,scientificClosures=0)
with output.open("x", encoding="utf-8",newline="\n") as f_out:
    print(json.dumps(report,indent=2,sort_keys=True,allow_nan=False),file=f_out)
