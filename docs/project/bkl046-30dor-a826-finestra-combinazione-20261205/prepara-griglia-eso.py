"""Freeze an A826 OUTPUT_WCS and its aligned ESO reference on an OH window."""
import argparse
from hashlib import file_digest, sha256
import json
from pathlib import Path
import sys

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument("project",type=Path)
parser.add_argument("runtime",type=Path)
parser.add_argument("destination",type=Path)
args=parser.parse_args()
sys.path.insert(0,str(args.runtime))
import numpy as np
from astropy.io import fits
from astropy.wcs import WCS


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream,"sha256").hexdigest()


def geometry(header):
    return [header[f"NAXIS{axis}"] for axis in (3,2,1)]


def values_from(header,keys):
    if any(header.count(k)!=1 for k in keys):
        raise ValueError("Missing or repeated reference WCS keyword")
    return {key:header[key] for key in keys}


root=args.project
source=root/"BKL046-30Dor-MUSE-cubo-ESO-20261203/ADP.2016-07-14T14-17-17.826.fits"
source_sha="c8c26b9698ad05b9aa9cf030da85e43c91c877dea4d75bf692b071263d3686a1"
projection=root/"BKL046-30Dor-A826-proiezione-IFU24-20261204/riscontro.json"
if digest(projection)!="0fee8aa9f97cdaf53d13e28d86b5679d877fa2c7659fc271166e3d1a5077cfa8":
    raise ValueError("Reference projection evidence differs")
if digest(source)!=source_sha:
    raise ValueError("Archived ESO cube differs")
data_header_pin=json.loads(projection.read_bytes())["referenceDataHeaderSha256"]
keys=[f"{prefix}{i}" for prefix in ("CRPIX","CRVAL","CTYPE","CUNIT") for i in (1,2,3)]
keys += [f"CD{i}_{j}" for i in (1,2,3) for j in (1,2,3)]
dest=args.destination
if dest.exists():
    raise FileExistsError(dest)

with fits.open(source,memmap=True) as original:
    data,stat=(original[name] for name in ("DATA","STAT"))
    if sha256(data.header.tostring().encode("ascii")).hexdigest()!=data_header_pin:
        raise ValueError("Historical reference header differs")
    wh=values_from(data.header,keys)
    if (values_from(stat.header,keys)!=wh or geometry(data.header)!=[3801,321,319]
            or geometry(stat.header)!=[3801,321,319] or wh["CTYPE3"]!="AWAV"
            or wh["CUNIT3"]!="Angstrom" or wh["CD3_3"]!=1.25):
        raise ValueError("Inconsistent historical spectral or spatial gridding")
    spectral=wh["CRVAL3"]+(np.arange(3801)+1-wh["CRPIX3"])*wh["CD3_3"]
    middle=int(np.argmin(np.abs(spectral-6568.74)))
    if abs(spectral[middle]-6568.74)>.01:
        raise ValueError("No matching historical OH channel")
    halo=3
    start,stop=middle-2-halo,middle+3+halo
    if not 0 <= start < stop <= len(spectral):
        raise ValueError("Window extends beyond archive")
    shape=(stop-start,321,319)
    # Keep CRPIX3 inside the sliced cube to simplify the CPL loader check.
    wh["CRVAL3"]=float(spectral[middle])
    wh["CRPIX3"]=float(middle-start+1)
    header=fits.Header(wh)
    synthetic=fits.PrimaryHDU(np.zeros(shape,dtype=np.uint8),header=header)
    expected=[fits.PrimaryHDU()]
    for hdu in (data,stat):
        h=header.copy()
        h["BUNIT"]=hdu.header["BUNIT"]
        expected.append(fits.ImageHDU(hdu.data[start:stop].copy(),header=h,name=hdu.name))
    a=WCS(data.header)
    b=WCS(synthetic.header)
    y,x,z=np.meshgrid([0,154,320],[0,160,318],np.arange(shape[0]))
    absolute=a.pixel_to_world_values(x,y,z+start)
    cropped=b.pixel_to_world_values(x,y,z)
    maximum_delta=[float(np.max(np.abs(left-right)))
                   for left,right in zip(absolute,cropped,strict=True)]
    tolerances=(1e-12,1e-12,1e-18)  # deg, deg, m in Astropy's canonical WCS units
    if not all(delta <= tolerance for delta,tolerance in zip(maximum_delta,tolerances,strict=True)):
        raise ValueError(f"Cropping changed world coordinates: {maximum_delta}")
    dest.mkdir()
    output_wcs=dest/"output-wcs.fits"
    reference=dest/"eso-reference-window.fits"
    synthetic.writeto(output_wcs,checksum=True)
    fits.HDUList(expected).writeto(reference,checksum=True)
    with fits.open(output_wcs,checksum=True) as actual, fits.open(reference,checksum=True,memmap=True) as cut:
        if actual[0].verify_checksum()!=1 or geometry(actual[0].header)!=list(shape):
            raise ValueError("WCS image reread failed")
        written=values_from(actual[0].header,keys)
        for key,value in wh.items():
            same=(written[key]==value if isinstance(value,str)
                  else np.isclose(written[key],value,rtol=0,atol=1e-14))
            if not same:
                raise ValueError(f"WCS changed on reread ({key})")
        on_disk=WCS(actual[0].header).pixel_to_world_values(x,y,z)
        maximum_delta=[float(np.max(np.abs(left-right)))
                       for left,right in zip(absolute,on_disk,strict=True)]
        if not all(delta <= tolerance for delta,tolerance in zip(maximum_delta,tolerances,strict=True)):
            raise ValueError(f"FITS formatting changed world coordinates: {maximum_delta}")
        for hdu in (data,stat):
            candidate=cut[hdu.name]
            if (candidate.verify_checksum()!=1 or values_from(candidate.header,keys)!=written
                or candidate.header["BUNIT"]!=hdu.header["BUNIT"]
                or candidate.data.tobytes()!=hdu.data[start:stop].tobytes()):
                raise ValueError(f"{hdu.name} archive readback differs")
core=spectral[middle-2:middle+3]
report={"archiveSha256":source_sha,"sourceDataHeaderSha256":data_header_pin,
        "wcs":written,"shapeZYX":list(shape),"zeroBasedArchiveInputPlanes":list(range(start,stop)),
        "zeroBasedCorePlanes":[3,4,5,6,7],"airWavelengthCoreAngstrom":core.tolist(),
        "spatialPixelCount":319*321,
        "coordinateCheckCount":int(x.size),"guardPlanesEachSide":halo,
        "maxWcsDifferenceDegDegMetre":maximum_delta,"wcsTolerancesDegDegMetre":tolerances,
        "products":{path.name:{"sha256":digest(path),"bytes":path.stat().st_size}
                    for path in (output_wcs,reference)},
        "scientificEquivalenceVerified":False}
with (dest/"ricevuta-griglia.json").open("x",encoding="utf-8",newline="\n") as out:
    json.dump(report,out,sort_keys=True,indent=2)
    out.write("\n")
print(json.dumps({"coreAngstrom":core.tolist(),"archivePlanes":[start,stop-1],"voxels":int(np.prod(shape))}))