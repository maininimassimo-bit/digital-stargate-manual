from collections import Counter
from hashlib import file_digest
from itertools import combinations
import json, math, sys, warnings
from pathlib import Path
from runpy import run_path
from statistics import median

NEIGHBOR="NEIGHBOR_IN_ISOLATION_RADIUS"
BANDS=("F438W","F606W","F814W")

def sha(path):
    with path.open("rb") as f:
        return file_digest(f,"sha256").hexdigest()
def need(ok,message):
    if not ok:
        raise ValueError(message)
def read(path,pin):
    need(sha(path)==pin,f"Source fingerprint differs: {path.name}")
    return json.loads(path.read_bytes())

def measurements(np, exposure, target_list, epoch_year, full_pam, previous, photometer):
    from astropy.time import Time
    start, images=exposure
    epoch=Time(start,format="mjd",scale="utc").jyear
    need(abs(float(epoch)-epoch_year)<0.001,"Unexpected epoch separation within visit")
    output={}
    for chip, g in target_list:
        sci,err,dq,wcs,(ox,oy)=images[chip]
        h,w=sci.shape
        pam=full_pam[chip][oy:oy+h,ox:ox+w]
        need(pam.shape==sci.shape,"PAM geometry differs")
        xy=wcs.world_to_pixel_values(*previous["project"](g,float(epoch)))
        args=(np,sci,err,dq,pam,xy,photometer["original"])
        result,before=photometer["measure"](*args)
        after=before
        if before==NEIGHBOR:
            veto=[]
            value,kind=photometer["hook"](*args,veto)
            need(len(veto)==1 and value is None and kind==before,"Original neighbor veto changed")
            result,after=photometer["continue"](*args,veto[0])
        status=dict(strict=before,diagnostic=after)
        if result is not None:
            rate=result["electrons"]["10"]/result["electrons"]["5"]
            offset=float(np.linalg.norm(np.asarray(result["centroid"])-np.asarray(xy)))
            status.update(growth=rate,centerOffsetPx=offset,
                          passesDiagnostic=rate>1 and offset<=photometer["maximumOffset"])
        else:
            status["passesDiagnostic"]=False
        output[str(g["source_id"])]=status
    return output

def colors(row):
    g={b:row[b]["growth"] for b in BANDS}
    return {f"{x}-{y}":-2500*math.log10(g[x]/g[y]) for x,y in combinations(BANDS,2)}

def main():
    root,base,repeat,tri,gaia_earlier,dependencies,output=map(Path,sys.argv[1:])
    sys.path.insert(0,str(dependencies))
    import astropy,numpy as np
    from astropy.io import fits
    from astropy.time import Time
    from astropy.wcs import WCS,FITSFixedWarning
    warnings.filterwarnings("ignore",category=FITSFixedWarning)
    need((np.__version__,astropy.__version__)==("2.3.5","7.2.0"),"Pinned runtime differs")
    rule=json.loads((root/"protocollo.json").read_bytes())
    pins=rule["pins"]
    previous=read(gaia_earlier/"riscontro.json",pins["previous"])
    design=read(tri/"protocollo.json",pins["design"])
    gaia_spec=read(gaia_earlier/"protocollo.json",pins["gaiaProtocol"])
    gaia_rows=read(base/"gaia-catalogo.json",gaia_spec["inputs"]["gaia"])["data"]
    catalog={str(g["source_id"]):g for g in gaia_rows}
    need(len(catalog)==len(gaia_rows),"Repeated Gaia IDs")
    candidates={}
    original_colors={}
    for f in previous["fields"]:
        for row in f["sources"]:
            if "colorChangeMmag" not in row:
                continue
            key=row["source"]
            need(key not in original_colors,"Target source repeats across chips or fields")
            original_colors[key]=row["colorChangeMmag"]
            candidates.setdefault(f["target"],[]).append((f["chip"],catalog[key]))
    need(len(original_colors)==8,"Original cohort differs")
    anchors=read(base/"acquisizione.json",design["anchorAcquisitionSha256"])
    new=read(tri/"acquisizione.json",pins["newAcquisition"])
    need(new["protocolSha256"]==sha(tri/"protocollo.json"),"New acquisition provenance")
    old_repeat=read(repeat/"acquisizione.json",design["existingRepeatAcquisitionSha256"])
    initial=read(base/"protocollo.json",anchors["protocolSha256"])
    codes = {"threeCode":tri/"analizza.py","baseCode":base/"misura.py",
             "repeatCode":repeat/"analizza.py","gaiaCode":base/"gaia-verifica.py"}
    for name,path in codes.items():
        need(sha(path)==gaia_spec["inputs"][name],f"Dependent module changed: {name}")
    t=run_path(str(codes["threeCode"]))
    identity=run_path(str(codes["gaiaCode"]))
    older=run_path(str(codes["repeatCode"]))
    standard=run_path(str(codes["baseCode"]))
    phot=dict(original=initial,measure=standard["measure"],hook=older["hook_measure"](codes["baseCode"]),
              maximumOffset=rule["maximumOffsetPixels"],**{"continue":t["refine_function"](codes["baseCode"])})
    pams={}
    for c in (1,2):
        x=base/f"UVIS{c}wfc3_map.fits"
        need(sha(x)==initial["pam"][str(c)],"PAM pin")
        pams[c]=fits.getdata(x)
    captures={
      "base":{r["observation"]:r["entries"][0]["sha256"] for r in anchors["records"]},
      "repeat":t["entries"](old_repeat), "new":t["entries"](new),
    }
    totals={kind:Counter() for kind in rule["epochs"]}
    deltas={kind:{c:[] for c in original_colors[next(iter(original_colors))]} for kind in rule["epochs"][1:]}
    fields=[]
    for field, g in sorted(candidates.items()):
        bucket=dict(target=field,epochs={})
        fields.append(bucket)
        expected=design["pairs"][field]
        epoch_ref=None
        for i, label in enumerate(rule["epochs"]):
            starts=[]
            exposures={}
            for b in BANDS:
                obs=expected[b][i]
                folder,tag=(base,"base") if i==0 else ((repeat,"repeat") if b=="F606W" else (tri,"new"))
                exposure=t["load"](folder/"source"/f"{obs}_flc.fits",captures[tag][obs],obs,field,b,(np,fits,WCS))
                starts.append(exposure[0])
                exposures[b]={"obs":obs,"data":exposure}
            if epoch_ref is None:
                epoch_ref=float(Time(starts[1],format="mjd",scale="utc").jyear)
            span=max(starts)-min(starts)
            e=dict(spanDays=span,observations={b:r["obs"] for b,r in exposures.items()},rows=[])
            bucket["epochs"][label]=e
            need(span<=rule["maxTriadSpanDays"],f"Epoch timing incompatible: {field} {label}")
            by_band={b:measurements(np,exposures[b]["data"],g,epoch_ref,pams,identity,phot) for b in BANDS}
            for chip,item in g:
                sid=str(item["source_id"])
                row={b:by_band[b][sid] for b in BANDS}
                output_row=dict(source=sid,chip=chip,bands=row)
                e["rows"].append(output_row)
                totals[label]["tested"]+=1
                for b,v in row.items():
                    totals[label][f"{b}:{v['strict']}"]+=1
                if all(x["strict"]=="ACCEPTED" for x in row.values()):
                    totals[label]["strictAllBands"]+=1
                if not all(x["passesDiagnostic"] for x in row.values()):
                    continue
                totals[label]["diagnosticAllBands"]+=1
                v=colors(row)
                output_row["colorChangeMmag"]=v
                if i==0:
                    need(all(abs(v[c]-original_colors[sid][c])<=1e-9 for c in v),"Original Gaia colors did not replay")
                else:
                    diff={c:v[c]-original_colors[sid][c] for c in v}
                    output_row["differenceFromReferenceMmag"]=diff
                    for c in diff:
                        deltas[label][c].append(diff[c])
    need(totals[rule["epochs"][0]]["diagnosticAllBands"]==8,"Original Gaia cohort not reproducible")
    stats={name:{color:dict(n=len(v),medianAbsolute=median(map(abs,v)) if v else None,
                       maxAbsolute=max(map(abs,v)) if v else None) for color,v in colorset.items()}
           for name,colorset in deltas.items()}
    matched=[]
    for f in fields:
        sets=[{r["source"] for r in f["epochs"][s]["rows"] if "colorChangeMmag" in r} for s in rule["epochs"]]
        matched.extend(sorted(set.intersection(*sets)))
    document=dict(protocolSha256=sha(root/"protocollo.json"),groups=fields,totals=totals,pairedMetrics=stats,
                  allEpochsDiagnostic=matched,scientificClosures=0,nativeExecutions=0)
    with output.open("x",encoding="utf-8",newline="\n") as f:
        json.dump(document,f,sort_keys=True,indent=2,allow_nan=False)
        f.write("\n")
    print(json.dumps(dict(totals=totals,paired=stats,allEpochs=len(matched)),sort_keys=True),flush=True)
if __name__=="__main__":
    main()

