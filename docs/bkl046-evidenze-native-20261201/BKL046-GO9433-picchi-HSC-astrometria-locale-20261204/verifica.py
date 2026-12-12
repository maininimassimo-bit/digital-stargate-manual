"""Estimate local astrometric translations without using the unresolved GO-9433 peaks."""
from collections import Counter, defaultdict
import csv
from hashlib import sha256
import io
import json
from math import cos,radians
from pathlib import Path
import runpy
import sys
import urllib.parse
import urllib.request
import warnings


HERE=Path(__file__).resolve().parent
BASE=HERE.parent
OLD=BASE/"BKL046-GO9433-picchi-HSC-programmi-indipendenti-20261204"
PINS={
    "prior":"aa7d954b8c5ff16fd85ffaa729382de856d19af46c8f68a6bb4dfe00fa152bc5",
    "shortMatch":"874637bb82c91657f9f8e46c79da85bc8ec68a1c8485c149a6dd1b5491bb8160",
    "visit01":"c5419f015e6e6c415cfa68d8cbad3be55e527c4f25dc064d0c558be0d42a2812",
    "visit95":"5bf9ca2cf91c5b28df790c5a66ff415dcddc4fa2ef94721b3539512471d3e412",
}
QUERY={"ra":"5.59616","dec":"-72.07365","radius":"0.0030","pagesize":5001}
URL="https://catalogs.mast.stsci.edu/api/v0.1/hsc/v3/summary/magaper2.csv?"+urllib.parse.urlencode(QUERY)
VISITS={"visit01":("j6mf01b0q","sourceExtension","first"),"visit95":("j6mf95l3q","targetExtension","second")}
MATCH=.15
INNER=1.5
OUTER=9.0
MATCH_WINDOW=.12
SEARCH=.60


def need(ok,message):
    if not ok:
        raise ValueError(message)


def digest(raw):
    return sha256(raw).hexdigest()


def read(path,key):
    raw=path.read_bytes()
    need(digest(raw)==PINS[key],f"Input pin changed: {key}")
    return raw


def csv_rows(raw):
    return list(csv.DictReader(io.StringIO(raw.decode("utf-8-sig"))))


def catalogue(fetch):
    path=HERE/"hsc-astrometria.csv"
    if not path.exists():
        need(fetch,"Archived local HSC field missing")
        with urllib.request.urlopen(urllib.request.Request(URL,headers={"Accept":"text/csv"}),timeout=30) as reply:
            need(reply.status==200 and reply.geturl()==URL,"Unexpected HSC transport")
            raw=reply.read(4_000_001)
        need(raw.startswith(b"MatchID,") and len(raw)<=4_000_000,"Unexpected HSC field response")
        with path.open("xb") as target:
            target.write(raw)
    raw=path.read_bytes()
    records=csv_rows(raw)
    need(0<len(records)<QUERY["pagesize"],"Incomplete HSC pagination")
    return records,digest(raw)


def main():
    report=Path(sys.argv[1])
    prior=json.loads(read(OLD/"riscontro.json","prior"))
    previous=[row for row in prior["rows"] if row["disposition"]=="UNRESOLVED"]
    need(len(previous)==4,"Unexpected unresolved sample")
    rows,sha=catalogue(len(sys.argv)>2 and sys.argv[2]=="fetch")
    sys.path.insert(0,"O:/BKL046-ACS-WFC-runtime-7.2.0")
    pixel_mode="pixels" in sys.argv[2:]
    if pixel_mode:
        sys.path.insert(0,str(BASE/"BKL046-F656N-NGC6440-pairability-20261204"/"runtime-scipy"))
        from scipy.ndimage import maximum_filter,median_filter
    from astropy.io import fits
    from astropy.wcs import WCS,FITSFixedWarning
    import numpy as np

    center=np.array([float(QUERY["ra"]),float(QUERY["dec"])])
    scale=np.array([3600*cos(radians(center[1])),3600])
    def local(sky):
        return (np.asarray(sky)-center)*scale

    all_points=local([[float(r["MatchRA"]),float(r["MatchDec"])] for r in rows])
    centres=[local(r["skyDegrees"]) for r in previous]
    clean=np.array([int(r["NumVisits"])>=4 and r["A_F606W"] and 15.<float(r["A_F606W"])<24.
                    for r in rows],dtype=bool)
    candidate_idx=np.flatnonzero(clean)
    candidate_pos=all_points[clean]
    need(len(candidate_pos)>10,"Too few HSC reference records")
    short=json.loads(read(BASE/"bkl046-ngc104-go9433-short-matches-v757"/"short-matches.json","shortMatch"))
    references=[r for r in short["sources"] if not(r["firstCoreFlags"]|r["secondCoreFlags"])]
    per_visit={}
    for visit,(root,ext,pos) in VISITS.items():
        path=BASE/"bkl046-ngc104-go9433-fits-v756"/f"{root}_flt.fits"
        read(path,visit)
        anchors=[]
        with warnings.catch_warnings():
            warnings.filterwarnings("ignore",category=FITSFixedWarning)
            with fits.open(path,memmap=True) as hd:
                for chip in (1,2):
                    wcs=WCS(hd["SCI",chip].header,fobj=hd)
                    if pixel_mode:
                        sci=hd["SCI",chip].data
                        dq=hd["DQ",chip].data
                        err=hd["ERR",chip].data
                        cx,cy=np.rint(wcs.all_world2pix([center],0,quiet=True)[0]).astype(int)
                        x0,x1=max(0,cx-205),min(sci.shape[1],cx+206)
                        y0,y1=max(0,cy-205),min(sci.shape[0],cy+206)
                        if x1-x0<=8 or y1-y0<=8:
                            continue
                        tile=sci[y0:y1,x0:x1].astype(np.float64)
                        sky=median_filter(tile,size=11)
                        e=err[y0:y1,x0:x1].astype(np.float64)
                        mask=dq[y0:y1,x0:x1]
                        threshold=(tile-sky)>=np.maximum(50.,5*e)
                        yx=np.argwhere(threshold&(tile==maximum_filter(tile,size=3))&(mask==0)&np.isfinite(tile)&(e>0))
                        pool=[]
                        for y,x in yx:
                            if not 3<=y<tile.shape[0]-3 or not 3<=x<tile.shape[1]-3:
                                continue
                            stamps=np.s_[y-2:y+3,x-2:x+3]
                            if np.any(mask[stamps]) or not np.isfinite(tile[stamps]).all():
                                continue
                            weights=np.maximum(tile[stamps]-sky[y,x],0)
                            if weights.sum()<=0:
                                continue
                            grid=np.arange(-2,3,dtype=float)
                            fx=x+x0+float((weights.sum(axis=0)*grid).sum()/weights.sum())
                            fy=y+y0+float((weights.sum(axis=1)*grid).sum()/weights.sum())
                            ordinal=int(chip*10**8+(y+y0)*4096+x+x0)
                            pool.append((ordinal,[fx,fy]))
                    else:
                        pool=[(i,r[pos]) for i,r in enumerate(references) if r[ext]==chip and
                              min(r["firstPeakAboveSky"],r["secondPeakAboveSky"])>=400.]
                    if not pool:
                        continue
                    projected=local(wcs.all_pix2world([xy for _,xy in pool],0))
                    anchors.extend((i,point) for (i,_),point in zip(pool,projected,strict=True)
                                   if np.isfinite(point).all() and np.linalg.norm(point)<=OUTER and
                                   min(np.linalg.norm(point-c) for c in centres)>=INNER)

        withheld={i for i,_ in sorted(anchors,key=lambda row:row[0])[::3]}
        votes=Counter()
        options=[]
        for i,point in anchors:
            shifts=candidate_pos-point
            close=np.flatnonzero(np.linalg.norm(shifts,axis=1)<=SEARCH)
            options.append((i,point,close))
            if i not in withheld:
                votes.update(tuple(map(int,shift)) for shift in np.rint(shifts[close]/.05))
        seed=np.asarray(votes.most_common(1)[0][0],dtype=float)*.05 if votes else np.array([0.,0.])

        def assigned(seed,training):
            choices=[]
            for ordinal,point,options_here in options:
                if (ordinal not in withheld)!=training or not len(options_here):
                    continue
                residual=np.linalg.norm(candidate_pos[options_here]-point-seed,axis=1)
                chosen=options_here[residual<=MATCH_WINDOW]
                if len(chosen)==1:
                    k=chosen[0]
                    choices.append((ordinal,int(candidate_idx[k]),candidate_pos[k]-point))
            multiplicity=Counter(k for _,k,_ in choices)
            return [row for row in choices if multiplicity[row[1]]==1]

        train=assigned(seed,True)
        refined=np.median([d for _,_,d in train],axis=0) if train else seed
        train=assigned(refined,True)
        shift=np.median([d for _,_,d in train],axis=0) if train else refined
        held=assigned(shift,False)
        used={k for _,k,_ in train}
        held=[r for r in held if r[1] not in used]
        p90=float(np.quantile([np.linalg.norm(d-shift) for _,_,d in held],.9)) if held else None
        qualified=bool(len(train)>=8 and len(held)>=4 and p90<=.10)
        per_visit[visit]=dict(eligibleAnchors=len(anchors),training=len(train),heldOut=len(held),qualified=qualified,
                             translationArcsec=shift.tolist(),heldOutP90Arcsec=p90,withheldBeforeMatching=len(withheld),
                             trainingOrdinalAndHscId=[[i,int(rows[k]["MatchID"])] for i,k,_ in train],
                             heldOutOrdinalAndHscId=[[i,int(rows[k]["MatchID"])] for i,k,_ in held])

    results=[]
    for row in previous:
        fit=per_visit[row["visit"]]
        corrected=local(row["skyDegrees"])+np.asarray(fit["translationArcsec"])
        dis=np.linalg.norm(all_points-corrected,axis=1)
        rank=np.argsort(dis)
        top=[dict(matchId=int(rows[i]["MatchID"]),arcsec=float(dis[i])) for i in rank[:3]]
        found=np.flatnonzero(dis<=MATCH)
        supporters=defaultdict(set)
        if fit["qualified"] and len(found)==1:
            selected=int(rows[found[0]]["MatchID"])
            meta=row["queryResponses"]["detail"]
            detail=(OLD/f'occurrence-{row["occurrence"]}-detail.csv').read_bytes()
            need(digest(detail)==meta["sha256"],"Archived detailed HSC result changed")
            for r in csv_rows(detail):
                if int(r["MatchID"])!=selected or r["PropID"] in ("","9433") or r["Filter"]!="F606W" or r["Detector"]!="ACS/WFC":
                    continue
                pos=local([float(r["SourceRA"]),float(r["SourceDec"])])
                if np.linalg.norm(pos-corrected)<=MATCH:
                    name=r["ImageName"].casefold().split("_")
                    need(len(name)>=5 and name[0]=="hst" and name[1]==r["PropID"],"Image programme failed")
                    supporters[r["PropID"]].add(name[2])
        good=fit["qualified"] and len(found)==1 and len(supporters)>=2 and sum(map(len,supporters.values()))>=4
        results.append(dict(occurrence=row["occurrence"],visit=row["visit"],
                            correctedRanking=top,numberWithinUnchangedRadius=len(found),
                            supportedByIndependentPrograms=bool(good),
                            independentPrograms={k:sorted(v) for k,v in sorted(supporters.items())}))
    data=dict(schema="BKL046_GO9433_LOCAL_HSC_TRANSLATION_V1",pins=PINS,hscQuery=URL,hscResponseSha256=sha,
              hscSummaryRows=len(rows),withheldCandidateRadiusArcsec=INNER,referenceMode="shortImageLocalMaxima" if pixel_mode else "sharedShortCatalogue",registration=per_visit,
              matchRadiusArcsec=MATCH,occurrences=results,falseSplitRateQualified=False,
              nativeExecutions=0,scientificClosures=0)
    with report.open("x",encoding="utf-8",newline="\n") as out:
        json.dump(data,out,sort_keys=True,indent=2,allow_nan=False)
        out.write("\n")
    for v,row in per_visit.items():
        print(v,{k:n for k,n in row.items() if not k.endswith("HscId")})
    print(json.dumps(results))


if __name__=="__main__":
    main()