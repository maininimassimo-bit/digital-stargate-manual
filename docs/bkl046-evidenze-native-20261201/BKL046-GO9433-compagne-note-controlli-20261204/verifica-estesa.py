"""Compare the GO-9433 control sample with two verified Deep47Tuc plate regions."""
from hashlib import sha256
import io
import json
from pathlib import Path
import sys
import warnings

HERE=Path(__file__).parent
BASE=HERE.parent
PAIRED=BASE/"BKL046-GO9433-coppie-saturazione-fisica-20261203"
DEEP=Path("O:/BKL046-ACS11677-DEEP47TUC-v1")
PINS={
    "parent":"804149208b08aad11c69ceaa4141273c16dab5ef3b75b31c73eb4cc2f180dee8",
    "controls":"5b6579ea526fbe99085a9f0738ee7c0c69b9ee20844349390b7d3c48e9180f80",
    "mosaicHeader":"098cdd4cb10134690dd3f180012536dde71b02b2f501cf9bd4bc43818563f784",
    "catalogue":"bcedbc057f9fc1a1dd0fb6d7c02a80a48c04ece8be041ef2ef90748f78d7a943",
    "localAstrometry":"a288d36efb9c8e8013a8a3e75df4e643c3bafd98413efa225211c3e08c1d797c",
    "core":"1912436947f7109ed71912efe2a154c0337ed546e4bcfb7537024ac7612c79a0",
    "anchorPositions":"4cf643631151ea9687be8d9e6aa333e891e581f2a28d935399c6e14cdc17c3bb",
    "region567":"e104bdd07da30a5b8feb590902411896b92d569c903e124cae32fd110d3e5f1e",
}
REGIONS=(
    ("core",(2515,3750),BASE/"BKL046-Deep47Tuc-registrazione-triangoli-20261204"/"riscontro.json"),
    ("region567",(2215,5450),BASE/"BKL046-GO9433-compagno-controllo-567-20261204"/"riscontro.json"),
)
MATCH_ARCSEC=.15

def read(path,key):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=PINS[key]:
        raise ValueError(f"Pin differs: {key}")
    return raw

def main():
    report=Path(sys.argv[1])
    raw=read(PAIRED/"verifica.py","parent")
    setup, boundary, _=raw.decode().partition("\nrows = []")
    if not boundary:
        raise ValueError("Pinned setup boundary absent")
    ns={"__name__":"fixed_engine","__file__":str(PAIRED/"verifica.py")}
    sys.argv=[ns["__file__"],str(BASE),str(PAIRED),"O:/BKL046-ACS-WFC-runtime-7.2.0"]
    exec(compile(setup,ns["__file__"],"exec"),ns)
    np,engine,p=ns["np"],ns["scope"],ns["p"]
    from astropy.io.fits import Header
    from astropy.wcs import WCS,FITSFixedWarning
    from astropy.wcs.utils import proj_plane_pixel_scales
    screening=json.loads(read(BASE/"BKL046-GO9433-controlli-senza-compagno-20261204"/"riscontro-intervisita.json","controls"))
    source_ids=screening["controlOrdinals"]
    if len(set(source_ids))!=74:
        raise ValueError("Frozen population differs")
    positions={(row["sourceOrdinal"],row["exposure"]):row["selectedPeakOffsetsVisit01Grid"] for row in screening["rows"]}
    astrometry=json.loads(read(BASE/"BKL046-GO9433-picchi-HSC-astrometria-locale-20261204"/"riscontro-fit-locale.json","localAstrometry"))
    c=np.array([3600*np.cos(np.deg2rad(-72.07365)),3600])
    shift=np.asarray(astrometry["registration"]["visit01"]["translationArcsec"])/c
    header=Header.fromstring(read(DEEP/"drz-primary-header.fits","mosaicHeader").decode("ascii"),sep="")
    with warnings.catch_warnings():
        warnings.filterwarnings("ignore",category=FITSFixedWarning)
        mosaic=WCS(header)
    pixel_scale=proj_plane_pixel_scales(mosaic)*3600
    assert np.allclose(pixel_scale,pixel_scale[0],rtol=1e-8)
    arcsec=float(pixel_scale[0])
    catalogue=np.loadtxt(io.BytesIO(read(DEEP/"catalog.txt","catalogue")),comments="#")
    catxy=catalogue[:,1:3]-1
    transforms=[]
    for name,origin,file in REGIONS:
        reg=json.loads(read(file,name))["registration"]
        if not reg["qualified"] or reg["reflected"] or reg["withheld"]<19:
            raise ValueError("Unqualified independent plate")
        transforms.append((name,np.asarray(origin),complex(*reg["complexSlope"]),complex(*reg["intercept"])))
    short=engine["read"](p["visits"]["visit01"][0],10)
    wcs_by_chip={chip:record[2] for chip,record in short.items()}
    del short
    def forward(wcs,point,origin,slope,intercept):
        nominal=mosaic.all_world2pix(wcs.all_pix2world([point],0)+shift,0)[0]-origin
        z=(nominal[...,0]+1j*nominal[...,1])*slope+intercept
        return np.stack((z.real,z.imag),axis=-1)+origin
    def backward(wcs,point,origin,slope,intercept):
        point=point-origin
        z=(point[...,0]+1j*point[...,1]-intercept)/slope
        sky=mosaic.all_pix2world(np.stack((z.real,z.imag),axis=-1)+origin,0)-shift
        return wcs.all_world2pix(sky,0,quiet=True,maxiter=30,tolerance=1e-5)
    # Convert the two independently solved plates to full-frame coordinates.
    # Average them prior to reading the screening outcomes. Validate this
    # extrapolation against other stars from GO-9433 in each target neighborhood.
    sys.path.insert(0,str(BASE/"BKL046-F656N-NGC6440-pairability-20261204"/"runtime-scipy"))
    from scipy.spatial import cKDTree
    slopes, intercepts=[],[]
    for _,origin,slope,intercept in transforms:
        zero=complex(*origin)
        slopes.append(slope)
        intercepts.append(intercept+zero-slope*zero)
    slope=sum(slopes)/2
    intercept=sum(intercepts)/2
    origin=np.zeros(2,dtype=float)
    centers={}
    for ordinal in source_ids:
        ref=engine["sources"][ordinal]
        centers[ordinal]=forward(wcs_by_chip[ref["sourceExtension"]],np.asarray(ref["first"]),origin,slope,intercept)
    anchors=json.loads(read(BASE/"BKL046-GO9433-compagno-controllo-567-20261204"/"coordinate-con-riferimenti.json","anchorPositions"))
    refxy=np.array([xy for i,xy in anchors["unrelatedAnchors"] if i not in source_ids])
    zz=(refxy[:,0]+1j*refxy[:,1])*slope+intercept
    xy=np.column_stack((zz.real,zz.imag))
    far=np.linalg.norm(xy[:,None,:]-np.asarray(list(centers.values()))[None,:,:],axis=2).min(axis=1)>25
    xy=xy[far]
    cat_ref=catxy[catalogue[:,3]<21]
    dist,index=cKDTree(cat_ref).query(xy,k=2)
    unique=np.bincount(index[:,0],minlength=len(cat_ref))[index[:,0]]==1
    trusted=(dist[:,0]<2.)&(dist[:,1]>2.)&unique
    anchor_xy=xy[trusted]
    residuals=dist[trusted,0]
    all_tree=cKDTree(xy)
    trusted_tree=cKDTree(anchor_xy)
    counts={"outsideCheckedRegions":0,"primaryUnmatchedOrAmbiguous":0,"primariesMatched":0,
            "primariesWithNeighbours":0,"cataloguedNeighbours":0,"cataloguedNeighboursDetected":0}
    entries=[]
    for ordinal in source_ids:
        ref=engine["sources"][ordinal]
        first=np.asarray(ref["first"])
        wcs=wcs_by_chip[ref["sourceExtension"]]
        center=centers[ordinal]
        eligible=len(all_tree.query_ball_point(center,400.))
        nearby=trusted_tree.query_ball_point(center,400.)
        p90=float(np.quantile(residuals[nearby],.9)) if nearby else None
        if eligible<5 or len(nearby)<5 or len(nearby)/eligible<.75 or p90>1.5:
            counts["outsideCheckedRegions"]+=1
            continue
        distances=np.linalg.norm(catxy-center,axis=1)*arcsec
        primary=np.flatnonzero(distances<=MATCH_ARCSEC)
        if len(primary)!=1:
            counts["primaryUnmatchedOrAmbiguous"]+=1
            continue
        k=primary[0]
        counts["primariesMatched"]+=1
        other=np.flatnonzero((distances>.15)&(distances<.80)&(catalogue[:,3]<28))
        relpos=backward(wcs,catxy[other],origin,slope,intercept)-first if len(other) else np.empty((0,2))
        cases=[]
        for i,vector in zip(other,relpos,strict=True):
            # Candidate-domain envelope. The frozen detector uses a two-pixel buffer
            # around radius 10 and per-exposure validity and signal checks.
            separation=float(np.linalg.norm(vector))
            if not 3<=separation<=12:
                continue
            nearby=[]
            for (star,frame),offsets in positions.items():
                if star!=ordinal:
                    continue
                gap=min(float(np.linalg.norm(np.asarray(q)-vector)) for q in offsets)
                if gap<=1.:
                    nearby.append(frame)
            cases.append(dict(deepId=int(catalogue[i,0]),f606w=float(catalogue[i,3]),f814w=float(catalogue[i,5]),
                              relativeMagnitudeF606W=float(catalogue[i,3]-catalogue[k,3]),
                              angularSeparationArcsec=float(distances[i]),shortGridSeparationPixels=separation,
                              matchedScreeningFrames=nearby))
        counts["primariesWithNeighbours"]+=bool(cases)
        counts["cataloguedNeighbours"]+=len(cases)
        counts["cataloguedNeighboursDetected"]+=sum(bool(row["matchedScreeningFrames"]) for row in cases)
        entries.append(dict(source=ordinal,anchorSupport=dict(eligible=eligible,matched=len(nearby),p90Pixels=p90),deepPrimaryId=int(catalogue[k,0]),
                            primaryMatchArcsec=float(distances[k]), cases=cases))
    if counts["outsideCheckedRegions"]+counts["primaryUnmatchedOrAmbiguous"]+len(entries)!=len(source_ids):
        raise ValueError("Primary accounting differs")
    selected=[case for row in entries if row["source"]==567 for case in row["cases"] if case["deepId"]==497093]
    if len(selected)!=1 or len(selected[0]["matchedScreeningFrames"])!=3:
        raise ValueError("Previously verified association did not replicate")
    data=dict(schema="BKL046_GO9433_CONTROL_DEEP_NEIGHBOURS_V2",pins=PINS,counts=counts,entries=entries,
              sourcePopulation=len(source_ids), associationArcsec=MATCH_ARCSEC,
              independentAnchorAccounting=dict(eligible=len(xy), uniquelyMatchedWithin2Px=len(anchor_xy)),
              neighbourEnvelope=dict(minArcsec=.15,maxArcsec=.80,shortGridPixels=[3,12],f606wLessThan=28),
              catalogueCompletenessQualified=False, falseSplitRateQualified=False,
              nativeExecutions=0, scientificClosures=0)
    with report.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(data,out,sort_keys=True,allow_nan=False,indent=2)
        out.write("\n")
    print(json.dumps(counts))

if __name__=="__main__":
    main()
