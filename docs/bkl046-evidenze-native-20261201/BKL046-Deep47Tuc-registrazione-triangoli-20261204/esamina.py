"""Project the four excluded GO-9433 positions after independent fit validation."""
from hashlib import sha256
from pathlib import Path
import io
import json
import sys
import warnings


HERE=Path(__file__).resolve().parent
BASE=HERE.parent
PRIOR=BASE/"BKL046-GO9433-Deep47Tuc-blend-HSC-20261204"
PINS={"registration":"1912436947f7109ed71912efe2a154c0337ed546e4bcfb7537024ac7612c79a0",
      "positions":"9ab33611afe7f2b43e15f2cdeb72a48dc80de29001386185bb0290f2afb4c2bb",
      "strip":"c504ba1fa5eb97ac380d7ae9d187a7d256019141568211828fda6cac5516f991",
      "source":"aa7d954b8c5ff16fd85ffaa729382de856d19af46c8f68a6bb4dfe00fa152bc5",
      "header":"098cdd4cb10134690dd3f180012536dde71b02b2f501cf9bd4bc43818563f784",
      "catalogue":"bcedbc057f9fc1a1dd0fb6d7c02a80a48c04ece8be041ef2ef90748f78d7a943"}
DEEP=Path("O:/BKL046-ACS11677-DEEP47TUC-v1")
OFFSET=(2515,3750)
RADIUS=.15


def read(path,key):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=PINS[key]:
        raise ValueError(f"Pin differs: {key}")
    return raw


def main():
    report=Path(sys.argv[1])
    sys.path[0:0]=[str(BASE/"BKL046-F656N-NGC6440-pairability-20261204"/"runtime-scipy"),
                   "O:/BKL046-ACS-WFC-runtime-7.2.0"]
    import numpy as np
    from astropy.io.fits import Header
    from astropy.wcs import WCS,FITSFixedWarning
    from astropy.wcs.utils import proj_plane_pixel_scales
    from scipy.ndimage import maximum_filter,gaussian_filter

    header=Header.fromstring(read(DEEP/"drz-primary-header.fits","header").decode("ascii"),sep="")
    with warnings.catch_warnings():
        warnings.filterwarnings("ignore",category=FITSFixedWarning)
        plate=WCS(header)
    scales=proj_plane_pixel_scales(plate)*3600
    if not np.allclose(scales,scales[0],rtol=1e-8):
        raise ValueError("Anisotropic catalogue association")
    scale=float(scales[0])
    radius=RADIUS/scale
    fit=json.loads(read(HERE/"riscontro.json","registration"))["registration"]
    if not fit["qualified"]:
        raise ValueError("Independent alignment unqualified")
    centres=np.asarray(json.loads(read(PRIOR/"riscontro.json","positions"))["candidateMosaicPixelPositions"])-OFFSET
    sky=centres[:,0]+1j*centres[:,1]
    registered=(sky.conj() if fit["reflected"] else sky)*complex(*fit["complexSlope"])+complex(*fit["intercept"])
    mapped=np.column_stack((registered.real,registered.imag))
    catalogue=np.loadtxt(io.BytesIO(read(DEEP/"catalog.txt","catalogue")),comments="#")
    xy=catalogue[:,1:3]-1-OFFSET
    raw=read(PRIOR/"deep47tuc-f606w-core-strip.bin","strip")
    strip=np.frombuffer(raw,">f4").reshape(850,10510)[:,2515:3365].astype(float)
    smooth=gaussian_filter(strip,1)-gaussian_filter(strip,4)
    yy,xx=np.nonzero(np.isfinite(smooth)&(smooth==maximum_filter(smooth,5)))
    maxima=np.column_stack((xx,yy))
    prior=json.loads(read(BASE/"BKL046-GO9433-picchi-HSC-programmi-indipendenti-20261204"/"riscontro.json","source"))
    indices=[row["occurrence"] for row in prior["rows"] if row["disposition"]=="UNRESOLVED"]
    if len(indices)!=len(mapped):
        raise ValueError("Position binding differs")
    rows=[]
    for occurrence,point in zip(indices,mapped,strict=True):
        x,y=np.rint(point).astype(int)
        window=strip[y-10:y+11,x-10:x+11]
        if window.shape!=(21,21) or not np.isfinite(window).all():
            raise ValueError("Incomplete independent aperture")
        d=np.linalg.norm(xy-point,axis=1)
        nearby=[]
        for i in np.argsort(d)[:3]:
            nearby.append(dict(id=int(catalogue[i,0]),distanceArcsec=float(d[i]*scale),
                               f606w=float(catalogue[i,3]),f814w=float(catalogue[i,5])))
        offsets=np.linalg.norm(maxima-point,axis=1)
        pix_index=int(offsets.argmin())
        peak_x,peak_y=maxima[pix_index]
        rows.append(dict(occurrence=occurrence,mosaicPixelZeroBased=(point+OFFSET).tolist(),
                         catalogueWithinFrozenRadius=int(np.count_nonzero(d<=radius)),
                         nearestCatalogue=nearby,nearestFilteredLocalMaximumArcsec=float(offsets[pix_index]*scale),
                         filteredLocalMaximumContrastElectronsPerSecond=float(smooth[peak_y,peak_x]),
                         finiteWindowPixels=int(np.isfinite(window).sum())))
    output=dict(schema="BKL046_GO9433_REGISTERED_DEEP47TUC_FOOTPRINT_V1",pins=PINS,
                pixelScaleArcsec=scale,matchRadiusArcsec=RADIUS,heldOutRegistrationP90Pixels=fit["withheldP90Pixels"],
                results=rows,detectionCompletenessQualified=False,falseSplitRateQualified=False,
                scientificClosures=0,nativeExecutions=0)
    with report.open("x",encoding="utf-8") as file:
        json.dump(output,file,indent=2,sort_keys=True,allow_nan=False)
        file.write("\n")
    print(json.dumps(rows))


if __name__=="__main__":
    main()
