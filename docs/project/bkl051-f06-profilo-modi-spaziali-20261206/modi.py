"""Measure cross-pair transfer of predeclared row and column flat modes."""
from hashlib import sha256
import json
from math import sqrt
from pathlib import Path
import runpy
import sys
import tempfile

ENGINE="13a5888260d13fd347fc980d579370481602f67fd2475f60036fcd850226ef59"
PRIOR="a0a2845825775faca8b769af2464a394d60fa6c847e5a06221a6ed48d3cd5c5d"
MODES=("rows","columns","additive","interaction","fullCentred")


def checked(path,digest):
    raw=path.read_bytes()
    assert sha256(raw).hexdigest()==digest,path
    return raw


def energy(x):
    return sum(a*a for a in x)


def modes(source):
    mean=sum(source)/16
    centred=[v-mean for v in source]
    rows=[sum(centred[i*4:i*4+4])/4 for i in range(4)]
    cols=[sum(centred[i::4])/4 for i in range(4)]
    row_proj=[rows[i//4] for i in range(16)]
    col_proj=[cols[i%4] for i in range(16)]
    additive=[a+b for a,b in zip(row_proj,col_proj,strict=True)]
    residual=[a-b for a,b in zip(centred,additive,strict=True)]
    assert sum(centred)==0 and energy(centred)==energy(row_proj)+energy(col_proj)+energy(residual)
    return dict(zip(MODES,(row_proj,col_proj,additive,residual,centred),strict=True))


def evaluate(first,second):
    a,b=map(modes,(first,second))
    e1,e2=map(lambda p:energy(p["fullCentred"]),(a,b))
    assert min(e1,e2)>0
    results={}
    for mode in MODES:
        transfer_ab=energy([x-y for x,y in zip(b["fullCentred"],a[mode],strict=True)])
        transfer_ba=energy([x-y for x,y in zip(a["fullCentred"],b[mode],strict=True)])
        results[mode]=dict(trainingPartRmsPpm=[sqrt(float(energy(p[mode])/16))*1e6 for p in (a,b)],
                           improvesFullProfileAgainstZero=[transfer_ab<e2,transfer_ba<e1],
                           residualRmsDifferencePpm=[
                               (sqrt(float(err/16))-sqrt(float(initial/16)))*1e6
                               for err,initial in ((transfer_ab,e2),(transfer_ba,e1))])
    return results


def main(work,output):
    prior_folder=work/"BKL051-F06-profilo-trasferimento-disgiunto-20261206"
    old=json.loads(checked(prior_folder/"riscontro.json",PRIOR))

    path=prior_folder/"trasferisci.py"
    checked(path,ENGINE)
    engine=runpy.run_path(str(path))
    original=engine["fit"]
    engine["run"].__globals__["fit"]=lambda a,b:dict(original(a,b),modes=evaluate(a,b))
    with tempfile.TemporaryDirectory(prefix="f06-flat-modes-") as directory:
        destination=Path(directory)/"stage.json"
        engine["run"](work,destination)
        result=json.loads(destination.read_bytes())
    summary=[]
    for group,prior in zip(result["byFilter"],old["byFilter"],strict=True):
        assert group["filter"]==prior["filter"] and group["pairs"]==prior["pairs"]
        for q,p in zip(group["assignments"],prior["assignments"],strict=True):
            assert {k:v for k,v in q.items() if k!="modes"}==p
        modes_summary={}
        for key in MODES:
            choices=[q["modes"][key] for q in group["assignments"]]
            assert len(choices)==120
            modes_summary[key] = dict(
                nominal=choices[0],
                improvesEachDirection=[sum(r["improvesFullProfileAgainstZero"][i] for r in choices) for i in (0,1)],
                improvesBothDirections=sum(all(r["improvesFullProfileAgainstZero"]) for r in choices),
                residualRmsDifferencePpmRange=[
                    [min(r["residualRmsDifferencePpm"][i] for r in choices),max(r["residualRmsDifferencePpm"][i] for r in choices)]
                    for i in (0,1)])
        summary.append({"filter":group["filter"],"pairs":group["pairs"],"modes":modes_summary})
    with output.open("x",encoding="utf-8",newline="\n") as f:
        json.dump({"schema":"BKL051_F06_M51_DISJOINT_PAIR_SPATIAL_MODE_TRANSFER_V1",
                   "frozenReadingEngineSha256":ENGINE,"priorTransferSha256":PRIOR,
                   "observedFlatFiles":result["observedFlatFiles"],"observedDarkFiles":result["observedDarkFiles"],
                   "assignmentsPerFilter":120,"meanRemovedBeforeProjection":True,
                   "independentAcquisitionsPerFilter":2,"usesSharedDarkWithinEachAssignment":False,
                   "physicalMonitorUsed":False,"productionQualified":False,"byFilter":summary},
                  f,separators=(",",":"),allow_nan=False)
        f.write("\n")


if __name__=="__main__":
    main(*map(Path,sys.argv[1:]))
