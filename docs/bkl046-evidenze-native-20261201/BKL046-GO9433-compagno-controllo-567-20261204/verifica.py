"""Check the frozen GO-9433 control against a separately aligned deep catalogue."""
from hashlib import sha256
from pathlib import Path
import csv
import io
import json
import runpy
import sys
import warnings

HERE = Path(__file__).parent
BASE = HERE.parent
DEEP = Path("O:/BKL046-ACS11677-DEEP47TUC-v1")
PINS = {
    "solver": "33ecbd68a3dc3a47b8e8c6d27a31de3fa4f2d84a2182bf928ed274316ff2f90a",
    "coordinates": "4cf643631151ea9687be8d9e6aa333e891e581f2a28d935399c6e14cdc17c3bb",
    "hsc": "ca2a993893146953a58b4366f5cdfde3a112a13e9fc881788df0d0263d8ad242",
    "catalogue": "bcedbc057f9fc1a1dd0fb6d7c02a80a48c04ece8be041ef2ef90748f78d7a943",
    "header": "098cdd4cb10134690dd3f180012536dde71b02b2f501cf9bd4bc43818563f784",
}
ORIGIN = (2215,5450)
SIZE = 850
ASSOCIATION_ARCSEC = .15

def read(path,key):
    content=path.read_bytes()
    if sha256(content).hexdigest()!=PINS[key]:
        raise ValueError(f"Data pin differs: {key}")
    return content

def main():
    report=Path(sys.argv[1])
    sys.path[0:0]=[str(BASE/"BKL046-F656N-NGC6440-pairability-20261204"/"runtime-scipy"),
                   "O:/BKL046-ACS-WFC-runtime-7.2.0"]
    import numpy as np
    from astropy.io.fits import Header
    from astropy.wcs import WCS,FITSFixedWarning
    from astropy.wcs.utils import proj_plane_pixel_scales
    from scipy.spatial import cKDTree
    solver=BASE/"BKL046-Deep47Tuc-registrazione-triangoli-20261204"/"verifica.py"
    assert read(solver,"solver")
    ns=runpy.run_path(str(solver))
    pack,unpack=ns["pack"],ns["unpack"]
    header=Header.fromstring(read(DEEP/"drz-primary-header.fits","header").decode("ascii"),sep="")
    with warnings.catch_warnings():
        warnings.filterwarnings("ignore",category=FITSFixedWarning)
        wcs=WCS(header)
    pixscale=proj_plane_pixel_scales(wcs)*3600
    assert np.allclose(pixscale,pixscale[0],rtol=1e-8)
    data=json.loads(read(HERE/"coordinate-con-riferimenti.json","coordinates"))
    target=np.asarray([row["peakCommonNominalMosaicPixel"] for row in data["peaks"]])-ORIGIN
    primary=np.asarray(data["peaks"][0]["primaryNominalMosaicPixel"])-ORIGIN
    cat=np.loadtxt(io.BytesIO(read(DEEP/"catalog.txt","catalogue")),comments="#")
    catxy=cat[:,1:3]-1-ORIGIN
    keep=np.all((catxy>0)&(catxy<SIZE),axis=1)
    cat_anchors=catxy[keep][np.argsort(cat[keep,3],kind="stable")][:250]
    hsc=list(csv.DictReader(io.StringIO(read(HERE/"hsc-cono.csv","hsc").decode("utf-8-sig"))))
    refs=sorted((r for r in hsc if r["A_F606W"] and int(r["A_F606W_N"] or 0)>=4 and r["AbsCorr"]=="Y"),
                key=lambda r:float(r["A_F606W"]))
    xy=wcs.all_world2pix([[float(r["MatchRA"]),float(r["MatchDec"])] for r in refs],0)-ORIGIN
    excluded=np.vstack((primary,target))
    outside=np.linalg.norm(xy[:,None,:]-excluded[None,:,:],axis=2).min(axis=1)>55
    margin=ns["SHIFT_LIMIT"]+10
    anchors=xy[outside & np.all((xy>margin)&(xy<SIZE-margin),axis=1)][:90]
    withheld=np.arange(len(anchors))%3==0
    fit=ns["solve"](pack(anchors),pack(cat_anchors),withheld,np,cKDTree)
    result=dict(schema="BKL046_GO9433_CONTROL_567_DEEP_CATALOGUE_V1",pins=PINS,
                sourceOrdinal=567, associationRadiusArcsec=ASSOCIATION_ARCSEC,
                candidateSkyAnchors=len(anchors), candidateCatalogueAnchors=len(cat_anchors),
                heldOutTargetsExcluded=True, registration=fit, verifiedCompanion=False,
                falseSplitRateQualified=False,nativeExecutions=0,scientificClosures=0)
    if fit["qualified"]:
        source=pack(np.vstack((primary,target)))
        if fit["reflected"]:
            source=source.conj()
        xy=unpack(source*complex(*fit["complexSlope"])+complex(*fit["intercept"]),np)
        records=[]
        for label, point in zip(["primary"]+[row["exposure"] for row in data["peaks"]],xy,strict=True):
            distances=np.linalg.norm(catxy-point,axis=1)*pixscale[0]
            closest=np.argsort(distances)[:3]
            records.append(dict(name=label, mosaicCoordinates=(point+ORIGIN).tolist(),
                                numberWithinRadius=int(np.count_nonzero(distances<=ASSOCIATION_ARCSEC)),
                                nearest=[dict(id=int(cat[i,0]), arcsec=float(distances[i]),
                                              f606w=float(cat[i,3]), f814w=float(cat[i,5])) for i in closest]))
        result["records"]=records
    with report.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(result,out,sort_keys=True,allow_nan=False,indent=2)
        out.write("\n")
    print(json.dumps({key:value for key,value in result.items() if key!="pins"}))

if __name__=="__main__":
    main()
