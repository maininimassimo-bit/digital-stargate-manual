from contextlib import ExitStack
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys

HERE=Path(__file__).parent
PLAN="0c2b3328ca19e7668e76fb17b48b41b55f335eb7f1521fa2e869f2805608e732"
A=HERE.parent/"BKL046-DECam-cromatico-g-r-v325"


def raw(path,pin):
    data=path.read_bytes()
    if sha256(data).hexdigest()!=pin:
        raise ValueError(f"Pin differs: {path.name}")
    return data


def load(path,pin):
    return json.loads(raw(path,pin))


plan=load(HERE/"protocollo.json",PLAN)
v325=load(A/"riscontro.json",plan["v325"])
old=load(A/"protocollo.json",plan["v325Plan"])
sky=load(HERE.parent/"BKL046-DECam-SkyMapper-doppia-banda-v392/riscontro.json",plan["v392"])
meta=load(HERE.parent/"BKL046-DECam-XP-g-r-v327/riscontro.json",plan["exposureMetadata"])
exposures={(row["field"],row["ccd"]):{band:row["header"][band]["EXPNUM"] for band in ("g","r")}
           for row in meta["pairs"]}
source=A/"misura.py"
lib={"__file__":str(source),"__name__":"pinned_original_apertures"}
exec(compile(raw(source,plan["v325Code"]),str(source),"exec"),lib)
np=lib["np"]
g=load(lib["G"]/"acquisizione.json",old["gInputsSha256"])
r=load(lib["R"]/"acquisizione-parziale.json",old["rInputsSha256"])["visits"]
eligible=load(lib["G"]/"riscontro.json",old["qualificationSha256"])
ky,kx=np.mgrid[-23:24,-23:24]
sub=(np.arange(plan["subpixel"])+0.5)/plan["subpixel"]-0.5


def measure(frame,xy,annulus):
    sci,dq,saturation,_=frame
    x,y=xy
    ix,iy=np.rint(xy).astype(int)
    pixels=sci[iy-23:iy+24,ix-23:ix+24].astype(float)
    qual=dq[iy-23:iy+24,ix-23:ix+24]
    if pixels.shape!=kx.shape or qual.shape!=kx.shape:
        return {}, {str(rad):"edge" for rad in plan["radii"]}
    dx,dy=kx+ix-x,ky+iy-y
    good=np.isfinite(pixels)&(qual==0)&(pixels<saturation)
    level=lib["background"](dx**2+dy**2,pixels,good,annulus)
    if level is None:
        return {}, {str(rad):"background-quality" for rad in plan["radii"]}
    distance=(dx[:,:,None,None]+sub[None,None,:,None])**2+(dy[:,:,None,None]+sub[None,None,None,:])**2
    measured={}
    absent={}
    for radius in plan["radii"]:
        w=np.mean(distance<radius**2,axis=(2,3))
        support=w>0
        if not good[support].all():
            absent[str(radius)]="aperture-quality"
            continue
        flux=float(np.sum(w[support]*(pixels[support]-level)))
        if not np.isfinite(flux) or flux<=0:
            absent[str(radius)]="flux"
            continue
        measured[str(radius)]=float(-2.5*np.log10(flux))
    return measured,absent


sky_index={f["field"]:f for f in sky["fields"]}
old_index={(f["field"],f["ccd"]):{s["sourceId"]:s for s in f["stars"]} for f in v325["pairs"]}
visits=[]
for pair in eligible["pairs"]:
    field,ccd=pair["field"],pair["ccd"]
    cohort=sky_index[field]
    positions={row["sourceId"]:row for row in pair["stars"] if row["bothValid"]}
    assert cohort["matches"].keys()<=positions.keys()
    with ExitStack() as stack:
        frames={"g":lib["image"](stack,lib["G"],g[pair["g"]],ccd),
                "r":lib["image"](stack,lib["R"],r[pair["r"]],ccd)}
        all_rows={}
        for sid in sorted(cohort["matches"]):
            star=positions[sid]
            base={}
            for band,frame in frames.items():
                sample,_=lib["evaluate"](frame,star[band]["xy"],old)
                base[band]=sample["fixed-0"]["instrumentalMag5"]
                previous=old_index[field,ccd][sid]["estimators"][band]["fixed-0"]["instrumentalMag5"]
                assert abs(previous-base[band])<1e-12
            variants={}
            for annulus in plan["annuli"]:
                label="-".join(map(str,annulus))
                measured={band:measure(frame,star[band]["xy"],annulus) for band,frame in frames.items()}
                paired={}
                missing={}
                for radius in map(str,plan["radii"]):
                    if any(radius not in row[0] for row in measured.values()):
                        missing[radius]={band:measured[band][1][radius] for band in measured if radius in measured[band][1]}
                        continue
                    shifts={band:measured[band][0][radius]-base[band] for band in ("g","r")}
                    paired[radius]={**shifts,"color":shifts["g"]-shifts["r"]}
                    if radius!="5" and "5" in paired:
                        paired[radius]["radiusOnlyColor"]=paired[radius]["color"]-paired["5"]["color"]
                variants[label]=dict(paired=paired,missing=missing)
            all_rows[sid]=variants
        expected=exposures[field,ccd]
        exp=cohort["exposures"][str(expected["g"])]
        assert exp["rExposure"]==expected["r"] and exp["stars"].keys()==all_rows.keys()
        for sid in all_rows:
            for band,frame in frames.items():
                previous=old_index[field,ccd][sid]["estimators"][band]["fixed-0"]["instrumentalMag5"]
                value=previous+frame[3]["MAGZERO"]-cohort["matches"][sid]["sm"+band.upper()]
                assert abs(value-exp["stars"][sid][band])<1e-10
        summaries={}
        for label in ("15-19","17-21"):
            summary={}
            for radius in map(str,plan["radii"]):
                rows={sid:row[label]["paired"][radius] for sid,row in all_rows.items() if radius in row[label]["paired"]}
                before=[exp["stars"][sid]["pairedColor"] for sid in rows]
                after=[exp["stars"][sid]["pairedColor"]+shift["color"] for sid,shift in rows.items()]
                summary[radius]=dict(n=len(rows),baselineMedian=median(before) if before else None,
                    expandedMedian=median(after) if after else None,
                    maxAbsColorChange=max((abs(row["color"]) for row in rows.values()),default=None),
                    maxAbsRadiusOnly=max((abs(row["radiusOnlyColor"]) for row in rows.values() if "radiusOnlyColor" in row),
                                        default=None))
            summaries[label]=summary
        visits.append(dict(field=field,ccd=ccd,stars=all_rows,summaries=summaries))
[target]=[row for row in visits if row["field"]=="NGC253"]
contrasts=[]
for a in (row for row in visits if row["field"]=="NGC1291"):
    for label in target["summaries"]:
        for radius,b in target["summaries"][label].items():
            c=a["summaries"][label][radius]
            if min(b["n"],c["n"])>=3:
                contrasts.append(dict(ngc1291Ccd=a["ccd"],annulus=label,radius=int(radius),
                    before=b["baselineMedian"]-c["baselineMedian"],after=b["expandedMedian"]-c["expandedMedian"]))
result=dict(schema="BKL046_DECAM_WIDE_APERTURE_COLOR_CONTROL_RESULT_V1",planSha256=PLAN,
            visits=visits,contrasts=contrasts,originalFixedApertureReproduced=True,zeroPointFit=False,
            nativeStarted=False,scientificClosures=0)
with Path(sys.argv[1]).open("x",encoding="utf-8",newline="\n") as out:
    json.dump(result,out,sort_keys=True,indent=2,allow_nan=False)
    out.write("\n")