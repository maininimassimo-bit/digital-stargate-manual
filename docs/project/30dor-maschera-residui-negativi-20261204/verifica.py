"""Check whether identified stellar residuals overlap the frozen diffuse comparison."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

CODE="85e9d5d2ae013de56d4ab28d1f8c0fcc95ad8d310c1d9e4a9ef908b3b2092443"
REPORT="51e3ba17bc2840e2e256754a0a70b19ad1c120fe24cfa4bac4a102e365dca59a"
STAR="245f7231f9cc66ae215161946178a7abe8d4cdec6280dd1c8ed9e49fe5cf9055"
RESIDUAL="cf97b7e9f6e7719d5656309fb202601bf4930b2b9c5e57565df2425c52f8ec25"
RADII=(0.75,1.0,1.5,2.1)


def pinned(path,pin):
    raw=Path(path).read_bytes()
    if sha256(raw).hexdigest()!=pin:
        raise ValueError(f"Different pinned bytes for {Path(path).name}")
    return raw


def plan(archive):
    stars=archive/"BKL046-30Dor-PSF-stelle-comuni-20261203/riscontro.json"
    residuals=archive/"BKL046-30Dor-residui-stellari-firmati-20261204/riscontro.json"
    catalog={row["gaiaId"]:(row["ra"],row["dec"]) for row in json.loads(pinned(stars,STAR))["candidates"]}
    records=json.loads(pinned(residuals,RESIDUAL))["rows"]
    identified={row["gaiaId"] for row in records
                if row["outsideAllLocalControls"] and row["signedAmplitudeDn"]<0}
    return {key:catalog[key] for key in sorted(identified)}


def nearest(sky, positions, np):
    from astropy import units as u
    from astropy.coordinates import SkyCoord
    if not positions:
        raise ValueError("Empty identified sample")
    coords=SkyCoord([p[0] for p in positions.values()]*u.deg,[p[1] for p in positions.values()]*u.deg)
    distances=np.asarray([sky.separation(p).arcsec for p in coords])
    return np.min(distances,axis=0)


def assess(distances,mask,ap,rim,images,chosen,scales,np):
    tiles={k:v for k,v in images.items() if k.startswith("LMC_")}
    left,right=chosen["DECam-N662"]
    values={**tiles,**{name:np.where(np.isfinite(left),left,right*scale) for name,scale in scales.items()}}
    result={}
    for radius in RADII:
        retained=mask & (distances>=radius)
        aperture,annulus=retained & ap,retained & rim
        count=[int(aperture.sum()),int(annulus.sum())]
        total=[int(ap.sum()),int(rim.sum())]
        pass_gate=all(2*n>=t for n,t in zip(count,total,strict=True))
        score={k:float(np.mean(v[aperture])-np.median(v[annulus])) for k,v in values.items()} if pass_gate else {}
        result[str(radius)]=dict(removedAperture=int((mask&ap).sum())-count[0],
                                 removedAnnulus=int((mask&rim).sum())-count[1],
                                 remainingAperture=count[0],remainingAnnulus=count[1],
                                 geometricAperture=total[0],geometricAnnulus=total[1],
                                 coveragePassed=pass_gate,contrasts=score)
    return dict(observedApertureNearestArcsec=float(np.min(distances[mask&ap])),
                observedAnnulusNearestArcsec=float(np.min(distances[mask&rim])),
                tests=result)


def main():
    directory,runtime,support,archive=map(Path,sys.argv[1:])
    positions=plan(archive)
    parent=archive/"BKL046-30Dor-MUSE-contrasto-pose-brevi-20261203"
    original=parent/"confronta.py"
    original_raw=pinned(original,CODE).decode()
    expected=json.loads(pinned(parent/"riscontro.json",REPORT))
    for anchor,insert in (
        ('    originals=state["contrasts_using"]','    star_distance=nearest(sky,positions,np)\n'),
        ('                cases.append(record)','                    record["stellarMask"]=assess(star_distance,mask,ap,rim,im,chosen,scales,np)\n'),
    ):
        if original_raw.count(anchor)!=1:
            raise ValueError("Unexpected replay boundary")
        original_raw=original_raw.replace(anchor,insert+anchor)
    head,marker,_=original_raw.partition('    with (directory/"riscontro.json").open')
    if not marker:
        raise ValueError("Output boundary absent")
    scope={"__file__":str(original),"assess":assess,"nearest":nearest,"positions":positions}
    exec(compile(head+"    return result\n",str(original),"exec"),scope)
    report=scope["main"]()
    tested=[]
    summary={str(radius):Counter() for radius in RADII}
    for row in report["rows"]:
        mask=row.pop("stellarMask",None)
        if mask is None:
            continue
        baseline={k:v for k,v in row["observed"].items() if k.startswith("LMC_")}
        baseline.update({k:v["DECam-N662"] for k,v in row["synthetic"].items()})
        for radius,trial in mask["tests"].items():
            counters=summary[radius]
            counters["cases"]+=1
            counters["casesWithRemovedAperture"]+=trial["removedAperture"]>0
            counters["casesWithRemovedAnnulus"]+=trial["removedAnnulus"]>0
            if trial["coveragePassed"]:
                c=trial["contrasts"]
                counters["coveragePassed"]+=1
                counters["allContrastsExactlyUnchanged"]+=c==baseline
                counters["anyContrastSignChange"]+=any(c[k]*baseline[k]<=0 for k in baseline)
        tested.append(dict(pair=row["pair"],apertureArcsec=row["radius"],wfc3=row["wfc3"],mask=mask))
    if report!=expected or len(tested)!=44:
        raise ValueError("Original 44-case report did not replay exactly")
    result=dict(schema="BKL046_30DOR_RESIDUAL_MASK_REPLAY_V1",identifiedNegativeStars=len(positions),
                coveredResidualSampleOnly=True,commonSupportGate=0.5,cases=tested,
                summary=summary,nativeExecutions=0,scientificClosures=0)
    with (directory/"riscontro.json").open("x",encoding="utf-8",newline="\n") as out:
        json.dump(result,out,sort_keys=True,indent=2,allow_nan=False)
        out.write("\n")
    print(json.dumps({"identified":len(positions),"summary":summary,
         "minimumApertureDistance":min(row["mask"]["observedApertureNearestArcsec"] for row in tested),
         "minimumAnnulusDistance":min(row["mask"]["observedAnnulusNearestArcsec"] for row in tested)},sort_keys=True))


if __name__=="__main__":
    main()