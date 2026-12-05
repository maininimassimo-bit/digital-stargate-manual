"""Check all six GO-9433 unmatched occurrences against independent HSCv3 visits."""
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
import csv
from hashlib import sha256
import io
import json
from pathlib import Path
import runpy
import sys
import urllib.parse
import urllib.request
import warnings


HERE=Path(__file__).resolve().parent
BASE=HERE.parent
OLD=BASE/"BKL046-GO9433-picchi-non-associati-20261203"
CLOSE_PAIRS=BASE/"bkl046-go9433-observed-close-pairs"/"report.json"
SHORT=BASE/"bkl046-ngc104-go9433-fits-v756"
SEPARATION=BASE/"BKL046-GO9433-compagno-archivio-indipendente-20261204"/"catalogo-hsc.py"
PINS={
    "prior":"92e2ae9c68cf1286b3857e290d06925a635eca6089c1ea271be291d87afcee10",
    "pairs":"6e3cd13ebe30b23492750acf5563446c0774264f620053311e998ddab45e9736",
    "visit01":"c5419f015e6e6c415cfa68d8cbad3be55e527c4f25dc064d0c558be0d42a2812",
    "visit95":"5bf9ca2cf91c5b28df790c5a66ff415dcddc4fa2ef94721b3539512471d3e412",
    "separation":"76a68169c36564aa9610e4a7d80e0a10cab1e6541a7707da109fa4e8b474320d",
}
VISITS={"visit01":"j6mf01b0q","visit95":"j6mf95l3q"}
CAT="https://catalogs.mast.stsci.edu/api/v0.1/hsc/v3/"
MATCH=.15
CONE=.00050
LIMIT=5001


def need(ok,message):
    if not ok:
        raise ValueError(message)


def digest(raw):
    return sha256(raw).hexdigest()


def read(path,key):
    raw=path.read_bytes()
    need(digest(raw)==PINS[key],f"Input pin changed: {key}")
    return raw


def table(tag,kind,sky,fetch):
    path=HERE/f"{tag}-{kind}.csv"
    endpoint={"summary":"summary/magaper2.csv","detail":"detailed.csv"}[kind]
    query=urllib.parse.urlencode(dict(ra=f"{sky[0]:.12f}",dec=f"{sky[1]:.12f}",
                                       radius=CONE,pagesize=LIMIT))
    url=CAT+endpoint+"?"+query
    if not path.exists():
        need(fetch,"Archived cone missing")
        with urllib.request.urlopen(urllib.request.Request(url,headers={"Accept":"text/csv"}),timeout=30) as reply:
            need(reply.status==200 and reply.geturl()==url,"Unverified HSC response")
            raw=reply.read(4_000_001)
        need(0<len(raw)<=4_000_000,"HSC payload bound")
        need(raw.startswith((b"MatchID,",b"CatID,")),"HSC response not CSV")
        with path.open("xb") as target:
            target.write(raw)
    raw=path.read_bytes()
    need(0<len(raw)<=4_000_000,"HSC cache size")
    rows=list(csv.DictReader(io.StringIO(raw.decode("utf-8-sig"))))
    need(len(rows)<LIMIT,"HSC cone reached pagination limit")
    return rows,dict(sha256=digest(raw),rows=len(rows),query=url)


def main():
    report=Path(sys.argv[1])
    fetch=len(sys.argv)>2 and sys.argv[2]=="fetch"
    read(SEPARATION,"separation")
    sep=runpy.run_path(str(SEPARATION))["sep"]
    prior=json.loads(read(OLD/"riscontro.json","prior"))
    pairs=json.loads(read(CLOSE_PAIRS,"pairs"))["pairs"]
    by_pair={tuple(row["sourceOrdinals"]):row for row in pairs}
    targets=[(i,r) for i,r in enumerate(prior["rows"],1) if r["sameVisitShort"]["state"]!="CONFIRMED"
             and r["otherVisitShort"]["state"]!="CONFIRMED"]
    need(len(targets)==6 and len(prior["rows"])==25,"Previous occurrence set changed")
    sys.path.insert(0,"O:/BKL046-ACS-WFC-runtime-7.2.0")
    from astropy.io import fits
    from astropy.wcs import WCS,FITSFixedWarning
    import numpy as np
    images={}
    target_coordinates=[]
    with warnings.catch_warnings():
        warnings.filterwarnings("ignore",category=FITSFixedWarning)
        for visit,root in VISITS.items():
            path=SHORT/f"{root}_flt.fits"
            read(path,visit)
            with fits.open(path,memmap=True) as hd:
                images[visit]={i:WCS(hd["SCI",i].header,fobj=hd) for i in (1,2)}
    for index,row in targets:
        visit=row["visit"]
        pair=by_pair[tuple(row["pair"])]
        members=pair[visit]["points"]
        need(members[0]["extension"]==members[1]["extension"] and
             pair[visit]["root"]==VISITS[visit],"Pair geometry changed")
        xy=row["sameVisitShort"]["targetPixel"]
        sky=images[visit][members[0]["extension"]].all_pix2world([xy],0)[0]
        need(np.isfinite(sky).all(),"Nonfinite reconstructed sky coordinates")
        target_coordinates.append((index,row,sky.tolist()))

    def assess(item):
        index,row,sky=item
        summary,smeta=table(f"occurrence-{index}","summary",sky,fetch)
        detail,dmeta=table(f"occurrence-{index}","detail",sky,fetch)
        nearby=sorted((sep(sky,(float(s["MatchRA"]),float(s["MatchDec"]))),int(s["MatchID"])) for s in summary)
        matches=[(distance,i) for distance,i in nearby if distance<=MATCH]
        independent=defaultdict(set)
        if len(matches)==1:
            selected=matches[0][1]
            for d in detail:
                if int(d["MatchID"])!=selected or d["PropID"] in ("","9433") or d["Filter"]!="F606W" or d["Detector"]!="ACS/WFC":
                    continue
                pos=tuple(float(d[k]) for k in ("SourceRA","SourceDec"))
                if sep(sky,pos)>MATCH:
                    continue
                name=d["ImageName"].casefold().split("_")
                need(len(name)>=5 and name[0]=="hst" and name[1]==d["PropID"],"HSC observing programme provenance")
                independent[d["PropID"]].add(name[2])
        disposition=("SUPPORTED_INDEPENDENT_CATALOGUE" if len(independent)>=2 and sum(map(len,independent.values()))>=4
                     else "AMBIGUOUS_CATALOGUE" if len(matches)>1 else "UNRESOLVED")
        return dict(occurrence=index,visit=row["visit"],exposure=row["exposure"],pair=row["pair"],
                    sameVisitRepeat=bool(row["repeatedInOtherLongExposures"]),skyDegrees=sky,
                    nearestSummary=[dict(matchId=i,distanceArcsec=d) for d,i in nearby[:3]],
                    matchesWithinRadius=len(matches),supportingPrograms={k:sorted(v) for k,v in sorted(independent.items())},
                    disposition=disposition,queryResponses=dict(summary=smeta,detail=dmeta))
    with ThreadPoolExecutor(max_workers=4) as pool:
        results=list(pool.map(assess,target_coordinates))
    confirmed=[r for r in results if r["disposition"]=="SUPPORTED_INDEPENDENT_CATALOGUE"]
    result=dict(schema="BKL046_GO9433_UNASSOCIATED_PEAKS_HSCV3_READBACK_V1",pins=PINS,
                shortReferenceSupportedOccurrences=19,hscTestedOccurrences=len(results),hscSupportedOccurrences=len(confirmed),
                hscSupportedDistinctSources=len({r["nearestSummary"][0]["matchId"] for r in confirmed}),
                unresolvedOrAmbiguousOccurrences=len(results)-len(confirmed),
                samePassbandIndependentRadiusArcsec=MATCH,rows=results,falseSplitRateQualified=False,
                nativeExecutions=0,scientificClosures=0)
    with report.open("x",encoding="utf-8",newline="\n") as out:
        json.dump(result,out,sort_keys=True,indent=2,allow_nan=False)
        out.write("\n")
    print(json.dumps({k:v for k,v in result.items() if k not in ("pins","rows")}))
    for r in results:
        print(json.dumps({k:r[k] for k in ("occurrence","nearestSummary","disposition","supportingPrograms")}))


if __name__=="__main__":
    main()