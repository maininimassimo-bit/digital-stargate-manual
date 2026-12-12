"""Measure an exploratory threshold curve on observed GO-9433 control stamps."""
from collections import Counter
from hashlib import sha256
import io
import json
from pathlib import Path
import runpy
import sys
import warnings

HERE=Path(__file__).parent
BASE=HERE.parent
PAIRED=BASE/"BKL046-GO9433-coppie-saturazione-fisica-20261203"
PRIOR=BASE/"BKL046-GO9433-compagne-note-controlli-20261204"
DEEP=Path("O:/BKL046-ACS11677-DEEP47TUC-v1")
SOURCE_HASH="239f3c5bf0c4350d5c95f6bf8019e578aedb8baca28ef29b642c3ea841532d11"
REPORT_HASH="c067956503529da8e5255e7f7e8d2a344a1de175e24d09a6090c653f8b9451db"
THRESHOLDS=(.02,.015,.01,.005)
MATCH=.15

def main():
    report=Path(sys.argv[1])
    path=PRIOR/"verifica-estesa.py"
    if sha256(path.read_bytes()).hexdigest()!=SOURCE_HASH:
        raise ValueError("Frozen readback source changed")
    prior=runpy.run_path(str(path))
    data=(PRIOR/"riscontro-esteso.json").read_bytes()
    if sha256(data).hexdigest()!=REPORT_HASH:
        raise ValueError("Catalogue comparison changed")
    by_star={row["source"]:row for row in json.loads(data)["entries"]}
    raw=prior["read"](PAIRED/"verifica.py","parent")
    setup,boundary,_=raw.decode().partition("\nrows = []")
    if not boundary:
        raise ValueError("Pinned setup boundary absent")
    ns={"__name__":"fixed_engine","__file__":str(PAIRED/"verifica.py")}
    sys.argv=[ns["__file__"],str(BASE),str(PAIRED),"O:/BKL046-ACS-WFC-runtime-7.2.0"]
    exec(compile(setup,ns["__file__"],"exec"),ns)
    np,engine,p=ns["np"],ns["scope"],ns["p"]
    if p["minimumRelativeCompanionFlux"]!=THRESHOLDS[0]:
        raise ValueError("Original threshold differs")
    sys.path.insert(0,str(BASE/"BKL046-F656N-NGC6440-pairability-20261204"/"runtime-scipy"))
    from scipy.spatial import cKDTree
    from astropy.io.fits import Header
    from astropy.wcs import WCS,FITSFixedWarning
    from astropy.wcs.utils import proj_plane_pixel_scales
    cat=np.loadtxt(io.BytesIO(prior["read"](DEEP/"catalog.txt","catalogue")),comments="#")
    cat=cat[cat[:,3]<28]
    tree=cKDTree(cat[:,1:3]-1)
    hdr=Header.fromstring(prior["read"](DEEP/"drz-primary-header.fits","mosaicHeader").decode("ascii"),sep="")
    with warnings.catch_warnings():
        warnings.filterwarnings("ignore",category=FITSFixedWarning)
        mosaic=WCS(hdr)
    scale=proj_plane_pixel_scales(mosaic)*3600
    assert np.allclose(scale,scale[0],rtol=1e-8)
    astrometry=json.loads(prior["read"](BASE/"BKL046-GO9433-picchi-HSC-astrometria-locale-20261204"/"riscontro-fit-locale.json","localAstrometry"))
    c=np.array([3600*np.cos(np.deg2rad(-72.07365)),3600])
    shift=np.asarray(astrometry["registration"]["visit01"]["translationArcsec"])/c
    slopes, intercepts=[],[]
    for name,origin,file in prior["REGIONS"]:
        fit=json.loads(prior["read"](file,name))["registration"]
        if not fit["qualified"] or fit["reflected"]:
            raise ValueError("Catalogue plate unqualified")
        z=complex(*origin)
        a=complex(*fit["complexSlope"])
        slopes.append(a)
        intercepts.append(complex(*fit["intercept"])+z-a*z)
    a,b=sum(slopes)/2,sum(intercepts)/2
    disk=engine["rsq"]<=p["footprintRadiusPixels"]**2
    tiny=engine["tiny"]
    refs=engine["sources"]
    raw_controls=json.loads(prior["read"](BASE/"BKL046-GO9433-controlli-senza-compagno-20261204"/"riscontro-intervisita.json","controls"))
    expected={(row["sourceOrdinal"],row["exposure"]):len(row["selectedPeakOffsetsShortGrid"]) for row in raw_controls["rows"]}
    reference=engine["read"](p["visits"]["visit01"][0],10)
    visit01={chip:record[2] for chip,record in reference.items()}
    del reference
    counts=Counter()
    peaks=[]
    for visit,xy_key,chip_key in (("visit01","first","sourceExtension"),("visit95","second","targetExtension")):
        short,*longs=p["visits"][visit]
        data=engine["read"](short,10)
        short_wcs={chip:record[2] for chip,record in data.items()}
        del data
        for index,root in enumerate(longs):
            registration=ns["baseline"]["registration"][visit] if index==0 else ns["repeat"]["registration"][root]
            if max(row["heldOutP90Px"] for row in registration.values())>.75:
                raise ValueError("Frozen registration unqualified")
            frames=engine["read"](root,340)
            for ext,(sci,dq,wcs,_,err) in frames.items():
                group=[i for i in by_star if refs[i][chip_key]==ext]
                if not group:
                    continue
                xy=np.array([refs[i][xy_key] for i in group])
                delta=np.asarray(registration[str(ext)]["translationPx"])
                xy=wcs.all_world2pix(short_wcs[ext].all_pix2world(xy,0),0,quiet=True,maxiter=30,tolerance=1e-5)+delta
                for star,pos in zip(group,xy,strict=True):
                    cut,flags,noise=(engine["stamp"](plane,pos) for plane in (sci,dq,err))
                    if cut is None:
                        counts["outside"]+=1
                        continue
                    sky=engine["sky"](cut,flags)
                    if sky is None or not np.isfinite(cut[tiny]).all() or not np.isfinite(noise[tiny]).all() or np.any(noise[tiny]<=0):
                        counts["background"]+=1
                        continue
                    if float(np.sum(cut[tiny]-sky,dtype=np.float64))<=0:
                        counts["primaryFlux"]+=1
                        continue
                    counts["valid"]+=1
                    local=engine["local_neighbours"](cut,flags,noise,disk,sky)
                    selected=[row for row in local if row["dq"]==0 and row["relativeCoreFlux"]>=min(THRESHOLDS)]
                    if sum(row["relativeCoreFlux"]>=THRESHOLDS[0] for row in selected)!=expected.get((star,root),0):
                        raise ValueError("Frozen threshold did not replicate")
                    if not selected:
                        continue
                    pixel=np.rint(pos)+np.asarray([row["offsetPixels"] for row in selected])-delta
                    world=wcs.all_pix2world(pixel,0)
                    # Use the same common grid as the frozen screen before applying
                    # the independently checked two-region catalogue plate.
                    w0=visit01[refs[star]["sourceExtension"]]
                    common=w0.all_world2pix(world,0,quiet=True,maxiter=30,tolerance=1e-5)
                    nominal=mosaic.all_world2pix(w0.all_pix2world(common,0)+shift,0)
                    z=(nominal[:,0]+1j*nominal[:,1])*a+b
                    primary=by_star[star]["deepPrimaryId"]
                    known={case["deepId"] for case in by_star[star]["cases"]}
                    for peak,px in zip(selected,np.column_stack((z.real,z.imag)),strict=True):
                        close=tree.query_ball_point(px,MATCH/scale[0])
                        catalogue_ids=sorted(int(cat[j,0]) for j in close if int(cat[j,0])!=primary)
                        status=("uniqueDistinctCatalogueSource" if len(catalogue_ids)==1 else
                                "ambiguousDistinctCatalogueSources" if len(catalogue_ids)>1 else "noDistinctCatalogueSource")
                        matched_known=(catalogue_ids[0] if len(catalogue_ids)==1 and catalogue_ids[0] in known else None)
                        peaks.append(dict(source=star,exposure=root,visit=visit,relativeCoreFlux=peak["relativeCoreFlux"],
                                          closestDistinctCandidates=catalogue_ids,status=status,
                                          matchedPreviouslyEnumeratedNeighbour=matched_known))
            del frames
    if counts!={"valid":441,"background":3}:
        raise ValueError(f"Original exposure accounting changed: {counts}")
    rows=[]
    for t in THRESHOLDS:
        selected=[peak for peak in peaks if peak["relativeCoreFlux"]>=t]
        known={(peak["source"],peak["matchedPreviouslyEnumeratedNeighbour"]) for peak in selected
               if peak["matchedPreviouslyEnumeratedNeighbour"] is not None}
        generic=Counter(peak["status"] for peak in selected)
        rows.append(dict(relativeCoreThreshold=t,peakOccurrences=len(selected),
                         distinctStarsWithSelectedPeak=len({peak["source"] for peak in selected}),
                         previouslyEnumeratedDistinctNeighbours=len(known),statusCounts=dict(generic),
                         distinctStarsWithNoCatalogueAssociation=len({peak["source"] for peak in selected
                             if peak["status"]=="noDistinctCatalogueSource"})))
    payload=dict(schema="BKL046_GO9433_OBSERVED_THRESHOLD_CURVE_V1",sourceSha256=SOURCE_HASH,
                 previousReportSha256=REPORT_HASH, associationArcsec=MATCH, counts=dict(counts),
                 rows=rows, peaks=peaks, frozenThresholdChanged=False, falseSplitRateQualified=False,
                 nativeExecutions=0, scientificClosures=0)
    encoded=json.dumps(payload,sort_keys=True,allow_nan=False,indent=2)+"\n"
    with report.open("x", encoding="utf-8", newline="\n") as out:
        out.write(encoded)
    print(json.dumps(rows))

if __name__=="__main__":
    main()
