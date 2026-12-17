from hashlib import sha256
import json
from pathlib import Path
import sys
import warnings


HERE=Path(__file__).resolve().parent
BASE=HERE.parent
DEEP=Path("O:/BKL046-ACS11677-DEEP47TUC-v1")
PINS={
    "control":"5b6579ea526fbe99085a9f0738ee7c0c69b9ee20844349390b7d3c48e9180f80",
    "shortMatch":"874637bb82c91657f9f8e46c79da85bc8ec68a1c8485c149a6dd1b5491bb8160",
    "shortFits":"c5419f015e6e6c415cfa68d8cbad3be55e527c4f25dc064d0c558be0d42a2812",
    "deepHeader":"098cdd4cb10134690dd3f180012536dde71b02b2f501cf9bd4bc43818563f784",
    "deepCatalogue":"bcedbc057f9fc1a1dd0fb6d7c02a80a48c04ece8be041ef2ef90748f78d7a943",
}


def need(value,message):
    if not value:
        raise ValueError(message)


def pinned(path,name):
    raw=path.read_bytes()
    need(sha256(raw).hexdigest()==PINS[name],f"Pin differs: {name}")
    return raw


def main():
    report=Path(sys.argv[1])
    sys.path.insert(0,"O:/BKL046-ACS-WFC-runtime-7.2.0")
    from astropy.io import fits
    from astropy.wcs import WCS,FITSFixedWarning
    import numpy as np

    control=json.loads(pinned(BASE/"BKL046-GO9433-controlli-senza-compagno-20261204"/"riscontro-intervisita.json","control"))
    checked=control["crossVisitPeakChecks"]
    need(len(checked)==1 and checked[0]["matchesAtOnePixel"],"Unexpected control target")
    ordinal=checked[0]["sourceOrdinal"]
    source=json.loads(pinned(BASE/"bkl046-ngc104-go9433-short-matches-v757"/"short-matches.json","shortMatch"))
    row=[s for s in source["sources"] if not(s["firstCoreFlags"]|s["secondCoreFlags"])][ordinal]
    pix=np.asarray(row["first"])
    samples=[]
    for r in control["rows"]:
        need(r["sourceOrdinal"]==ordinal,"Unexpected additional source")
        samples.extend(pix+np.asarray(offset) for offset in r["selectedPeakOffsetsVisit01Grid"])
    coords=np.array([pix,*samples])
    image=BASE/"bkl046-ngc104-go9433-fits-v756"/"j6mf01b0q_flt.fits"
    pinned(image,"shortFits")
    with warnings.catch_warnings():
        warnings.filterwarnings("ignore",category=FITSFixedWarning)
        with fits.open(image,memmap=True) as hd:
            need(hd[0].header["PROPOSID"]==9433,"Unexpected reference programme")
            sky=WCS(hd["SCI",row["sourceExtension"]].header,fobj=hd).all_pix2world(coords,0)
        hdr=fits.Header.fromstring(pinned(DEEP/"drz-primary-header.fits","deepHeader").decode("ascii"),sep="")
        need(hdr["PROPOSID"]==11677 and "F606W" in (hdr["FILTER1"],hdr["FILTER2"]),"Unexpected independent product")
        projected=WCS(hdr).all_world2pix(sky,0)
    import io
    catalogue=np.loadtxt(io.BytesIO(pinned(DEEP/"catalog.txt","deepCatalogue")),comments="#")
    need(catalogue.shape==(51480,9) and np.isfinite(projected).all(),"Unexpected catalogue or WCS")
    dims=np.array([hdr["NAXIS1"],hdr["NAXIS2"]])
    inside=list(map(bool,((projected>=0)&(projected<dims)).all(axis=1)))
    row_distance=[]
    for pos,onsky in zip(projected,inside,strict=True):
        if onsky:
            d=np.linalg.norm(catalogue[:,1:3]-pos-1,axis=1)
            i=int(d.argmin())
            row_distance.append(dict(pixelDistance=float(d[i]),catalogueId=int(catalogue[i,0])))
        else:
            row_distance.append(None)
    result=dict(schema="BKL046_GO9433_RECURRING_PEAK_INDEPENDENT_FOOTPRINT_V1",pins=PINS,
              sourceOrdinal=ordinal,go9433PrimarySkyDegrees=sky[0].tolist(),
              go9433PeakSkyDegrees=sky[1:].tolist(),deep47TucF606wDimensions=dims.tolist(),
              deep47TucProjectedPositions=projected.tolist(),inFootprint=inside,
              catalogueNearbyForFootprintOnly=row_distance,independentCompanionConfirmed=False,
              catalogueFrameAlignmentQualified=False,nativeExecutions=0,scientificClosures=0)
    with report.open("x",encoding="utf-8",newline="\n") as out:
        json.dump(result,out,sort_keys=True,indent=2,allow_nan=False)
        out.write("\n")
    print(json.dumps({k:v for k,v in result.items() if k not in ("pins",)}))


if __name__=="__main__":
    main()