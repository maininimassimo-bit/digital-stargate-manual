"""Measure controlled dropout of detector columns at observed and repeated phases."""
import hashlib
import json
from pathlib import Path
import sys
from collections import defaultdict

PIN="79156a0a17bb0ef8553250adfbd46e1692e452df69da64aa70e12d4a987f50f6"
SOURCE="BKL046-N11B-Drizzle-Diversita-Fasi-20261207"

def checked(path, expected):
    raw=path.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=expected:
        raise ValueError(f"Digest mismatch: {path.name}")
    return raw

def main(base,runtime,engine,archive,protocol):
    plan=json.loads(checked(protocol,PIN))
    drivers=base/SOURCE
    code=checked(drivers/"verifica.py",plan["phaseDriverSha256"]).decode("ascii")
    old_protocol=drivers/"protocollo.json"
    checked(old_protocol,plan["phaseProtocolSha256"])
    old_result=json.loads(checked(drivers/"riscontro.json",plan["phaseResultSha256"]))
    target='                                    evidence.append(dict(source=source,filter=band,visit=visit,alignment=alignment,'
    if code.count(target)!=1:
        raise ValueError("Pinned phase replay interface changed")
    result=[]

    def audit(source,band,visit,alignment,scale,phase,pixfrac,inside,a,b,repeated,coadd,np):
        def mask(frame,start,width):
            weights=frame["weights"].copy()
            removed=int(np.count_nonzero(weights[:,start:start+width]))
            weights[:,start:start+width]=0
            return dict(frame,weights=weights),removed
        pixels=int(inside.sum())
        for width in plan["columnWidths"]:
            first,first_removed=mask(a,plan["firstFrameStartColumn"],width)
            wa=np.asarray(coadd([first],scale,pixfrac,alignment,phase)[1],dtype=float)
            for layout,field in (("sameLocalColumns","secondFrameCoincidentStartColumn"),
                                 ("separatedLocalColumns","secondFrameSeparatedStartColumn")):
                measures={}
                for name,frame in (("observed",b),("repeatedLocalPhase",repeated)):
                    other,removed=mask(frame,plan[field],width)
                    wb=np.asarray(coadd([other],scale,pixfrac,alignment,phase)[1],dtype=float)
                    count=(wa>0).astype(int)+(wb>0)
                    eff=np.zeros_like(wa)
                    sum2=wa*wa+wb*wb
                    np.divide((wa+wb)**2,sum2,out=eff,where=sum2>0)
                    measures[name]=dict(atLeastOne=int(np.count_nonzero(inside&(count>=1))),
                                        both=int(np.count_nonzero(inside&(count==2))),
                                        effective=int(np.count_nonzero(inside&(eff>=plan["effectiveCountThreshold"]))))
                result.append(dict(source=source,filter=band,visit=visit,alignment=alignment,scaleArcsec=scale,
                    outputPhase=phase,pixfrac=pixfrac,nativeColumnWidth=width,layout=layout,corePixels=pixels,
                    removedInputPixels=[first_removed,removed],modes=measures))

    inserted=("                                    audit(source,band,visit,alignment,scale,phase,pixfrac,"
              "inside,a,b,repeated,coadd,np)\n")
    scope=dict(__name__="frozen_phase_driver",audit=audit)
    exec(compile(code.replace(target,inserted+target),"frozen-phase-driver","exec"),scope)
    actual=scope["main"](base,runtime,engine,archive,old_protocol)
    if json.loads(json.dumps(actual))!=old_result or len(result)!=4*len(old_result["results"]):
        raise ValueError("Original phase geometry or factorial roster did not reproduce")
    np=sys.modules["numpy"]
    groups=defaultdict(list)
    for row in result:
        for name,metrics in row["modes"].items():
            group=f"{row['pixfrac']}/{row['nativeColumnWidth']}/{row['layout']}/{name}"
            groups[group].append({k:100*v/row["corePixels"] for k,v in metrics.items()})
    summary={}
    for name,rows in sorted(groups.items()):
        summary[name]=dict(configurations=len(rows),medianCoveragePct={
            metric:float(np.median([row[metric] for row in rows])) for metric in rows[0]})
    def identity(row):
        return tuple(row[k] for k in ("source","filter","visit","alignment","scaleArcsec","outputPhase","pixfrac","nativeColumnWidth"))
    layouts=defaultdict(dict)
    for row in result:
        key=identity(row)
        if row["layout"] in layouts[key]:
            raise ValueError("Duplicate controlled case")
        layouts[key][row["layout"]]=row
    comparison=defaultdict(list)
    for items in layouts.values():
        same,apart=items["sameLocalColumns"],items["separatedLocalColumns"]
        for phase in ("observed","repeatedLocalPhase"):
            group=f"{same['pixfrac']}/{same['nativeColumnWidth']}/{phase}"
            comparison[group].append({metric:100*(apart["modes"][phase][metric]-same["modes"][phase][metric])/same["corePixels"]
                                      for metric in same["modes"][phase]})
    paired={}
    for name,rows in sorted(comparison.items()):
        paired[name]={metric:dict(medianPctPoints=float(np.median([row[metric] for row in rows])),
                           rangePctPoints=[min(row[metric] for row in rows),max(row[metric] for row in rows)],
                           improvedCases=sum(row[metric]>0 for row in rows),
                           worsenedCases=sum(row[metric]<0 for row in rows))
                      for metric in rows[0]}
    return dict(schema="BKL046_N11B_DRIZZLE_CONTROLLED_COLUMN_GAPS_RESULT_V1",protocolSha256=PIN,
                phaseReplayReproduced=True,results=result,summary=summary,separatedMinusSame=paired,
                scienceFluxCompared=False,nativeExecutions=0,scientificClosures=0)

if __name__=="__main__":
    *inputs,out=map(Path,sys.argv[1:])
    report=main(*inputs)
    with out.open("x",encoding="utf-8",newline="\n") as stream:
        json.dump(report,stream,sort_keys=True,indent=2,allow_nan=False)
        stream.write("\n")
