"""Compare ZTF native-pixel noise scales on identical sky support."""
from hashlib import sha256
import json
from pathlib import Path
import sys

ARCHIVE=Path("U:/coordinatore-r4-bkl046")
EARLIER=ARCHIVE/"BKL046-ZTF-M20-Rumore-Nativo-20261208"
SAMPLER=Path("O:/BKL046-ZTF-M20-Fondo-Locale-2019-20261208/misura.py")
PLAN_HASH="64eeac680768171927532e6aca881b8eae39ee322d7124d4715e279cfc43e113"
EARLIER_CODE="40fddbd9a82bd6c47ee942586a7a178f5dfed3374ca7bc857280da1ab054f700"
SAMPLER_HASH="57613c6192ce20015ba938f636f3d087ccded1c3a47e49395938692d20589a7e"


def require(ok,reason):
    if not ok:
        raise ValueError(reason)


def pinned(path,want):
    raw=path.read_bytes()
    require(sha256(raw).hexdigest()==want,f"SOURCE_PIN {path.name}")
    return raw


def margin(values,total):
    observed=sorted(values)
    unknown=total-len(observed)
    rank=(total+1)//2
    require(total%2==1 and unknown>=0,"PLAN_SIZE")
    return [observed[rank-unknown-1] if rank>unknown else None,
            observed[rank-1] if rank<=len(observed) else None]


def main(root,data,output):
    lib=dict(__name__="native_sampler")
    exec(compile(pinned(SAMPLER,SAMPLER_HASH),str(SAMPLER),"exec"),lib)
    algorithms=dict(__name__="prior_noise")
    exec(compile(pinned(EARLIER/"misura.py",EARLIER_CODE),str(EARLIER/"misura.py"),"exec"),algorithms)
    sample,measure=(algorithms[k] for k in ("sample","measure"))
    np,u,SkyCoord=(lib[key] for key in ("np","u","SkyCoord"))
    protocol=json.loads(pinned(root/"protocollo.json",PLAN_HASH))
    config=json.loads(pinned(EARLIER/"protocollo.json",protocol["originalProtocolSha256"]))
    before=json.loads(pinned(EARLIER/"riscontro.json",protocol["initialNoiseSha256"]))
    baseline=json.loads(pinned(data/"riscontro-finale.json",protocol["reportSha256"]))
    pairs=[p for p in baseline["pairs"] if "comparisonMinusBaselineDn" in p]
    require(all(sum(p["group"]==g for p in pairs)==n for g,n in protocol["acceptedGroups"].items()),
            "PAIR_SCOPE")
    index={}
    for name,pin in {**config["manifests"],**protocol["extraManifests"]}.items():
        raw=pinned(data/name,pin)
        for row in json.loads(raw):
            key=row["ref"],row["kind"]
            require((name=="acquisizione.json" and key not in index) or
                    (name!="acquisizione.json" and index[key].get("unavailable")),"PRODUCT_SCOPE")
            index[key]=row
    require(len(index)==112,"PRODUCT_ROSTER")
    axis=np.arange(-config["gridExtentArcsec"],config["gridExtentArcsec"]+1,config["gridArcsec"])
    east,north=[a.ravel() for a in np.meshgrid(axis,axis)]
    d=np.hypot(east,north)
    inner,outer=config["radiiArcsec"]
    keep=(d>=inner)&(d<=outer)
    east,north=east[keep],north[keep]
    az=np.arctan2(north,east)%(2*np.pi)
    sectors=np.floor(az*(8/(2*np.pi))).astype(int)
    target=SkyCoord(*config["target"],unit="deg",frame="icrs")
    sky=SkyCoord(east*u.arcsec,north*u.arcsec,frame=target.skyoffset_frame()).transform_to("icrs")

    def get(ref,kind):
        info=index[ref,kind]
        name=f"ztf_{ref}_000282_zr_c11_o_q2_{kind}.fits"
        require(info["file"]==name,"PRODUCT_PATH")
        return lib["read_image"](data/name,info["sha256"])

    rows=[]
    previous={p["baseline"]:p for p in before["pairs"]}
    previous_count=0
    for pair in pairs:
        observations={}
        for side in ("baseline","comparison"):
            ref=pair[side]
            science,mask=(get(ref,kind) for kind in ("sciimg","mskimg"))
            observations[side]={step:sample(science,mask,sky,step,lib) for step in (1,2)}
        primary={str(step):measure(observations["baseline"][step],observations["comparison"][step],config,np)
                 for step in (1,2)}
        if pair["baseline"] in previous:
            require(primary==previous[pair["baseline"]]["measurements"],"PREVIOUS_NOISE_DRIFT")
            previous_count+=1
        support=np.ones(len(sky),dtype=bool)
        for side in observations:
            for center,contrast,_ in observations[side].values():
                support &= np.isfinite(center)&np.isfinite(contrast)

        def common_results(which):
            def restricted(side,step):
                center,contrast,gain=observations[side][step]
                return np.where(which,center,np.nan),np.where(which,contrast,np.nan),gain
            return {str(step):measure(restricted("baseline",step),restricted("comparison",step),config,np)
                    for step in (1,2)}

        matched=common_results(support)
        scale=None
        sector_results=[]
        if all(r["status"]=="MEASURED" for r in matched.values()):
            require(matched["1"]["nCommon"]==matched["2"]["nCommon"]==int(support.sum()),"SHARED_SUPPORT")
            scale=matched["2"]["varianceDifferenceDn2"]-matched["1"]["varianceDifferenceDn2"]
            for sector in range(8):
                sub=common_results(support & (sectors!=sector))
                if all(r["status"]=="MEASURED" for r in sub.values()):
                    sector_results.append(sub["2"]["varianceDifferenceDn2"]-sub["1"]["varianceDifferenceDn2"])
        rows.append(dict(group=pair["group"],year=pair["year"],baseline=pair["baseline"],
                         comparison=pair["comparison"],primary=primary,matched=matched,
                         scaleDifferenceDn2=scale,leaveOneSectorOutCount=len(sector_results),
                         leaveOneSectorOutRange=[min(sector_results),max(sector_results)] if sector_results else None))
    require(previous_count==len(previous)==10,"PREVIOUS_ROSTER")
    summary={}
    for group,total in protocol["plannedGroups"].items():
        cohort=[r for r in rows if r["group"]==group]
        valid=[r for r in cohort if r["scaleDifferenceDn2"] is not None]
        dv1=[r["matched"]["1"]["varianceDifferenceDn2"] for r in valid]
        dv2=[r["matched"]["2"]["varianceDifferenceDn2"] for r in valid]
        scale=[r["scaleDifferenceDn2"] for r in valid]
        summary[group]=dict(planned=total,matched=len(valid),firstScaleIncrease=sum(x>0 for x in dv1),
            secondScaleIncrease=sum(x>0 for x in dv2),scaleDifferencePositive=sum(x>0 for x in scale),
            medianVarianceDifference1=float(np.median(dv1)) if valid else None,
            medianVarianceDifference2=float(np.median(dv2)) if valid else None,
            medianPairedScaleDifference=float(np.median(scale)) if valid else None,
            upperScaleDifference=max(scale) if valid else None,lowerScaleDifference=min(scale) if valid else None,
            robustAllEightSectorOmissionsPositive=sum(r["leaveOneSectorOutCount"]==8 and
                r["leaveOneSectorOutRange"][0]>0 for r in valid),
            finitePlanMedianVarianceDifference1Bounds=margin(dv1,total),
            finitePlanMedianPairedScaleDifferenceBounds=margin(scale,total))
    result=dict(schema="BKL046_ZTF_M20_NOISE_EXTENDED_SHARED_SUPPORT_V1",planSha256=PLAN_HASH,skyPoints=len(sky),
                previousMeasurementsReplayed=previous_count,summary=summary,pairs=rows,
                nativeExecutions=0,scientificClosures=0)
    with output.open("x",encoding="utf-8",newline="\n") as writer:
        writer.write(json.dumps(result,sort_keys=True,indent=2,allow_nan=False)+"\n")
    print(json.dumps(summary,sort_keys=True))


if __name__=="__main__":
    main(*(Path(x) for x in sys.argv[1:]))