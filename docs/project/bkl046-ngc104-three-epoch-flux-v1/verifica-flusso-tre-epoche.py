"""Compare NGC104 short exposures across 2018, 2025 and 2026 on common DQ support."""
from contextlib import ExitStack
from hashlib import file_digest
from itertools import combinations
import json
from pathlib import Path
import runpy
import sys

base=Path(__file__).resolve().parent
previous=Path(r"O:\BKL046-NGC104-controlli-positivi-v1")
measuring=runpy.run_path(str(previous/"verifica-flusso.py"))
np,fits=measuring["np"],measuring["fits"]
radii=(3,6,9,12)
annuli=((16,22),(20,28))


def require(ok, detail):
    if not ok:
        raise ValueError(detail)


def sha(path):
    with path.open("rb") as stream:
        return file_digest(stream,"sha256").hexdigest()


def per_pair(stamps, distance):
    valid=stamps[0][1]&stamps[1][1]
    core=distance<=3
    measures=[]
    for r in radii:
        aperture=distance<=r
        valid_aperture=valid&aperture
        common=int(valid_aperture.sum())
        for low,high in annuli:
            sky=valid&(distance>=low)&(distance<=high)
            row=dict(radius=r,annulus=[low,high],support=common/int(aperture.sum()),
                     validAperturePixels=common,skyPixels=int(sky.sum()))
            if not valid[core].all() or row["support"]<.97 or sky.sum()<100:
                measures.append(dict(row,status="INSUFFICIENT_SUPPORT"))
                continue
            first,second=(float((data[valid_aperture]-np.median(data[sky])).sum()) for data,_ in stamps)
            if min(first,second)<=0:
                measures.append(dict(row,status="NONPOSITIVE_SIGNAL"))
                continue
            delta=200*(second-first)/(first+second)
            measures.append(dict(row,status="MEASURED",rates=[first,second],differencePct=delta))
    return measures


def summarize(rows):
    output=[]
    for r in radii:
        stars=[[v["differencePct"] for v in row.get("measures",[])
                if v["radius"]==r and v["status"]=="MEASURED"] for row in rows]
        valid=[x for x in stars if len(x)==len(annuli)]
        absvals=[abs(x) for star in valid for x in star]
        output.append(dict(radius=r,measuredBothBackgrounds=len(valid),
                           withinFivePctBoth=sum(max(map(abs,x))<=5 for x in valid),
                           medianAbsoluteDifferencePct=float(np.median(absvals)) if absvals else None,
                           maximumAbsoluteDifferencePct=max(absvals,default=None)))
    return output


def load_sources():
    past=previous/"riscontro-astrometria-ngc104.json"
    latest=base/"riscontro-astrometria-17979.json"
    old=json.loads(past.read_bytes())
    new=json.loads(latest.read_bytes())
    require(new["referenceSha256"]==sha(past),"Reference astrometry changed")
    anchor="jdg302ctq"
    roots={}
    positions={}
    for rec in old["pairedHoldout"]:
        left,right=rec["roots"]
        if left!=anchor:
            continue
        roots.update({r:dict(old["exposures"][r],epochLabel="2018" if r==anchor else "2025")
                      for r in (left,right)})
        positions[right]={v["gaiaDR3"]:v["right"] for v in rec["matches"]}
        earlier=positions.setdefault(anchor,{})
        for row in rec["matches"]:
            sid=row["gaiaDR3"]
            require(sid not in earlier or earlier[sid]==row["left"],sid)
            earlier[sid]=row["left"]
    paths=dict(measuring["files"])
    for name,exposure in new["results"].items():
        require(all(v["status"]=="PASS" for v in exposure["chips"].values()),name)
        paths[name]=base/"flc"/f"{name}_flc.fits"
        roots[name]=dict(exposure,epochLabel="2026")
        positions[name]=exposure["points"]
    return roots,paths,positions,dict(original=sha(past),added=sha(latest))


def main():
    roots,paths,points,pins=load_sources()
    pairs=[(a,b) for a,b in combinations(paths,2) if "2026" in (roots[a]["epochLabel"],roots[b]["epochLabel"])]
    require(len(pairs)==7,"Unexpected cohort")
    pam_base=measuring["pam_base"]
    pam_pins=json.loads((pam_base/"protocollo.json").read_bytes())["files"]
    areas={}
    for chip in (1,2):
        p=pam_base/f"wfc{chip}_newpam.fits"
        require(sha(p)==pam_pins[p.name],p)
        areas[chip]=fits.getdata(p)
    distance=np.hypot(*np.mgrid[-28:29,-28:29])
    results={}
    with ExitStack() as stack:
        images={}
        for root,path in paths.items():
            require(sha(path)==roots[root]["sha256"],path)
            image=stack.enter_context(fits.open(path,memmap=False))
            require(image[0].header["EXPTIME"]==40 and image[0].header["ROOTNAME"].lower()==root,root)
            images[root]=image
        for a,b in pairs:
            sources=sorted(points[a].keys()&points[b].keys(),key=int)
            rows=[]
            for sid in sources:
                stamps=[measuring["read"](images[root],points[root][sid],areas) for root in (a,b)]
                if any(item is None for item in stamps):
                    rows.append(dict(gaiaDR3=sid,status="EDGE"))
                else:
                    rows.append(dict(gaiaDR3=sid,status="COMPARED",measures=per_pair(stamps,distance)))
            results[f"{a}+{b}"]=dict(roots=[a,b],epochs=[roots[r]["epochLabel"] for r in (a,b)],
                                    catalogueIntersection=len(sources),summary=summarize(rows),sources=rows)
    report=dict(astrometryPins=pins,inputsSha256={k:v["sha256"] for k,v in roots.items()},
                pamSha256={k:v for k,v in pam_pins.items() if k.endswith("_newpam.fits")},
                minimumSupport=.97,allowedDq=[0,64],results=results,saturationRecoveryQualified=False,
                scientificClosures=0)
    output=base/"riscontro-flusso-tre-epoche.json"
    payload=(json.dumps(report,indent=2,sort_keys=True,allow_nan=False)+"\n").encode()
    if sys.argv[1:]==["--verify"]:
        require(output.read_bytes()==payload,"Read-back differs")
    else:
        require(not sys.argv[1:],"Unknown arguments")
        with output.open("xb") as stream:
            stream.write(payload)
    print(json.dumps({k:dict(stars=v["catalogueIntersection"],radius3=v["summary"][0],
                              radius12=v["summary"][-1]) for k,v in results.items()}))


if __name__=="__main__":
    main()
