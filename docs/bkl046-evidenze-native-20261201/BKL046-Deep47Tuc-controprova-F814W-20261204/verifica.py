"""Confirm the cross-filter Deep47Tuc pixel translation and inspect F814W."""
from hashlib import file_digest,sha256
import io
import json
from pathlib import Path
import runpy
import sys
import warnings


HERE=Path(__file__).resolve().parent
BASE=HERE.parent
OLD=BASE/"BKL046-Deep47Tuc-completezza-sorgenti-artificiali-20261204"
DEEP=Path("O:/BKL046-ACS11677-DEEP47TUC-v1")
PINS={"positions":"14d55e8d591f0ba87b5edb665a9d8ef3fb410793322c461b2f207df563d3bedc",
      "vHeader":"098cdd4cb10134690dd3f180012536dde71b02b2f501cf9bd4bc43818563f784",
      "iHeader":"00ad513ba45da7bfbc47a0ec02d5c2ae9ece61a91fcdb7f44f681bae64621b8a",
      "catalogue":"bcedbc057f9fc1a1dd0fb6d7c02a80a48c04ece8be041ef2ef90748f78d7a943",
      "artificial":"6f5af00fe2c6baba606074419d3a1da039e234c6ae1facf38f341eead9dade7e"}
ROWS=(4050,4540)
COLS=(2215,2750)
TOLERANCE=1.5
ASSOCIATION_ARCSEC=.15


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
    from scipy.spatial import cKDTree

    i_raw=read(HERE/"f814w-primary-header.fits","iHeader")
    v_raw=read(DEEP/"drz-primary-header.fits","vHeader")
    i_header=Header.fromstring(i_raw.decode("ascii"),sep="")
    if i_header["PROPOSID"]!=11677 or i_header["BITPIX"]!=-32 or "F814W" not in (i_header["FILTER1"],i_header["FILTER2"]):
        raise ValueError("Unexpected F814W primary product")
    width=i_header["NAXIS1"]
    start=len(i_raw)+ROWS[0]*width*4
    end=len(i_raw)+ROWS[1]*width*4-1
    strip=HERE/"f814w-strip.bin"
    if not strip.exists():
        acquire=runpy.run_path(str(HERE/"acquisisci.py"))
        metadata=json.loads((HERE/"acquisizione-header.json").read_bytes())
        raw,_,_=acquire["fetch"](start,end,metadata["etag"],metadata["objectBytes"])
        with strip.open("xb") as file:
            file.write(raw)
    raw=strip.read_bytes()
    if len(raw)!=end-start+1 or sha256(raw).hexdigest()!="ebe1f7e59c19d4b8b1647a9c34dac1262291b09434dd5cbed8649afba1063060":
        raise ValueError("F814W range length mismatch")
    pixels=np.frombuffer(raw,">f4").reshape(ROWS[1]-ROWS[0],width)[:,COLS[0]:COLS[1]].astype(float)
    origin=np.array([COLS[0],ROWS[0]])

    position=json.loads(read(BASE/"BKL046-Deep47Tuc-registrazione-triangoli-20261204"/"riscontro-picchi.json","positions"))
    v_targets=np.array([row["mosaicPixelZeroBased"] for row in position["results"]])
    with (OLD/"mainseq.txt").open("rb") as file:
        if file_digest(file,"sha256").hexdigest()!=PINS["artificial"]:
            raise ValueError("Artificial table pin changed")
        file.seek(0)
        artificial=np.loadtxt(file,usecols=(1,2,7,8))
    keep=np.linalg.norm((artificial[:,:2]-1)[:,None]-v_targets[None],axis=2).min(axis=1)<=200
    vectors=artificial[keep,2:4]-artificial[keep,:2]
    selected=np.arange(len(vectors))%3!=0
    shift=np.median(vectors[selected],axis=0)
    withheld=np.linalg.norm(vectors[~selected]-shift,axis=1)
    if len(withheld)<50 or np.quantile(withheld,.9)>.10:
        raise ValueError("F606W to F814W artificial offsets not stable")
    targets=v_targets+shift-origin
    with warnings.catch_warnings():
        warnings.filterwarnings("ignore",category=FITSFixedWarning)
        iwcs=WCS(i_header)
        vwcs=WCS(Header.fromstring(v_raw.decode("ascii"),sep=""))
    nominal=iwcs.all_world2pix(vwcs.all_pix2world(v_targets,0),0)-origin
    angscale=float(proj_plane_pixel_scales(iwcs)[0]*3600)

    catalogue=np.loadtxt(io.BytesIO(read(DEEP/"catalog.txt","catalogue")),comments="#")
    cat=catalogue[:,1:3]-1+shift-origin
    smooth=gaussian_filter(pixels,1)-gaussian_filter(pixels,4)
    yy,xx=np.nonzero(np.isfinite(smooth)&(smooth==maximum_filter(smooth,5)))
    all_peak_tree=cKDTree(np.column_stack((xx,yy)))
    strengths=smooth[yy,xx]
    idx=np.argsort(strengths,kind="stable")[-4000:]
    positions=np.column_stack((xx[idx],yy[idx]))
    tree=cKDTree(positions)
    valid=np.all((cat>20)&(cat<np.array(pixels.shape[::-1])-20),axis=1)&(catalogue[:,5]<24)
    testcat=cat[valid]
    d,idx=tree.query(testcat)
    eligible=np.bincount(idx,minlength=len(positions))[idx]==1
    matched=(d<=TOLERANCE)&eligible
    if np.count_nonzero(matched)<20:
        raise ValueError("Insufficient independent F814W catalogue check")
    records=[]
    for row,point,reference in zip(position["results"],targets,nominal,strict=True):
        x,y=np.rint(point).astype(int)
        stamp=pixels[y-10:y+11,x-10:x+11]
        if stamp.shape!=(21,21) or not np.isfinite(stamp).all():
            raise ValueError("Invalid F814W verification window")
        dist,index=tree.query(point)
        ratio=angscale*dist
        records.append(dict(occurrence=row["occurrence"],f814wPixelZeroBased=(point+origin).tolist(),
                    nominalWcsDifferencePixels=float(np.linalg.norm(reference-point)),
                    nearestAllFilteredPeakArcsec=float(angscale*all_peak_tree.query(point)[0]),
                    nearestRetainedFilteredPeakArcsec=float(ratio),filteredPeakWithinRadius=bool(ratio<=ASSOCIATION_ARCSEC),
                    retainedPeakContrastElectronsPerSecond=float(smooth[tuple(positions[index][::-1])]),
                    finitePixels=int(np.count_nonzero(np.isfinite(stamp)))))
    result=dict(schema="BKL046_DEEP47TUC_F814W_CONTROL_V1",pins=PINS,
                rasterByteRange=[start,end],rasterSha256=sha256(raw).hexdigest(),
                artificialTrainingRows=int(selected.sum()),artificialWithheldRows=int((~selected).sum()),
                nativeShiftPixels=shift.tolist(),artificialWithheldP90Pixels=float(np.quantile(withheld,.9)),
                realCatalogueReferenceCount=len(testcat),realCatalogueUniqueMatched=int(matched.sum()),
                realCatalogueMedianDistancePixels=float(np.median(d)),
                associationRadiusArcsec=ASSOCIATION_ARCSEC,records=records,independentF814wPhotometryQualified=False,
                perPositionCompletenessQualified=False,scientificClosures=0,nativeExecutions=0)
    with report.open("x",encoding="utf-8") as file:
        json.dump(result,file,sort_keys=True,indent=2,allow_nan=False)
        file.write("\n")
    print(json.dumps(result))


if __name__=="__main__":
    main()
