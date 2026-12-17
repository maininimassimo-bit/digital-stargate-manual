"""Transfer the frozen NGC288 peak comparator to NGC104 without threshold changes."""
import ast
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import tempfile
import sys

ROOT=Path(__file__).parent
FILES={
    "ngc104Engine":"0345c7fc244dcded196f989caef615dad1bc8c581f5ef61142ae0da21916479d",
    "ngc104Report":"9b57559999f03ea868d961b85d253a6e959669cefc62f53861bf9afaf565e6e7",
    "ngc288Engine":"511453753c1e567a5189c8d7bf64cefce9709baa555f452df455f350ea304053",
    "ngc288Plan":"a23cc3bb4ae8aaf35f5e156aa2cb0e8057c74890be53f7012e57afed6ed3b4d6",
    "ngc288Report":"02247dd9351bb37becff43b5ab5277ae438cba96bd23f98b1dcfe39205e864e4",
}


def pinned(path,name):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=FILES[name]:
        raise ValueError(f"Pin differs: {name}")
    return raw


def main(older,peak,runtime,scipy,output):
    sys.path[:0]=[str(runtime),str(scipy)]
    import numpy as np
    from astropy.io import fits
    from scipy.sparse import csr_matrix
    from scipy.sparse.csgraph import maximum_bipartite_matching
    source=older/"misura.py"
    engine=pinned(source,"ngc104Engine").decode()
    expected=json.loads(pinned(older/"riscontro.json","ngc104Report"))
    comparator=peak/"misura.py"
    tree=ast.parse(pinned(comparator,"ngc288Engine").decode())
    metric,=[node for node in tree.body if isinstance(node,ast.FunctionDef) and node.name=="metric"]
    symbols={}
    exec(compile(ast.Module(body=[metric],type_ignores=[]),str(comparator),"exec"),symbols)
    plan=json.loads(pinned(peak/"protocollo.json","ngc288Plan"))
    previous=json.loads(pinned(peak/"riscontro.json","ngc288Report"))
    witness=[]
    def record(*args):
        witness.append(symbols["metric"](args,np,csr_matrix,maximum_bipartite_matching,plan))
    marker='        rate=float(composite[valid].sum())'
    if engine.count(marker)!=1:
        raise ValueError("Frozen transition boundary differs")
    engine=engine.replace(marker,'        if width==3:\n            capture_transition(distance,valid,truth,dict(direct=long_rate,wing=composite))\n'+marker)
    scope=dict(__file__=str(source),__name__="ngc104_peak_replay",capture_transition=record)
    exec(compile(engine,str(source),"exec"),scope)
    home=ROOT.resolve(strict=True)
    with tempfile.TemporaryDirectory(prefix="ngc104-peak-replay-",dir=home) as tmp:
        target=Path(tmp).resolve(strict=True)
        if target.parent!=home or not target.name.startswith("ngc104-peak-replay-"):
            raise ValueError("Unexpected temporary directory")
        report=target/"riscontro.json"
        scope["main"](report,fits,np)
        if json.loads(report.read_bytes())!=expected:
            raise ValueError("Parent recomposition did not reproduce")
    trials=[r for r in expected["records"] if r["status"]=="MEASURED"]
    if len(trials)!=len(witness) or len(trials)!=4 or {r["mode"] for r in trials}!={"flt"}:
        raise ValueError("Matched support changed")
    rows=[dict(case={k:r[k] for k in ("mode","long","donor","reference","skyAnnulusPx")},**w)
          for r,w in zip(trials,witness,strict=True)]
    kept=[r for r in rows if r["status"]=="MEASURED"]
    summary={}
    for level in plan["thresholds"]:
        methods={}
        for arm in ("direct","wing"):
            metrics=[r["levels"][level][arm] for r in kept]
            methods[arm]={k:sum(r[k] for r in metrics)
                          for k in ("candidatesInBand","referenceInBand","unmatchedInBand","missedInBand","matchesInCollar")}
        summary[level]=dict(ngc104=methods,ngc288={arm:previous["summary"][str(level)][arm] for arm in ("direct","wing")})
    result=dict(schema="BKL046_ACS_NGC104_PEAK_TRANSFER_V1",pins=FILES,
                matchedTrials=len(trials),longExposureCount=len({r["long"] for r in trials}),sourceCount=expected["sourceCount"],
                priorReproduced=True,usesSamePeakDetector=True,rows=rows,summary=summary,
                endpointStatuses=dict(Counter(r["status"] for r in rows)),
                astrophysicalFalseDetectionValidated=False,nativeExecutions=0,scientificClosures=0)
    with output.open("x",encoding="utf-8",newline="\n") as writer:
        json.dump(result,writer,sort_keys=True,indent=2,allow_nan=False)
        writer.write("\n")


if __name__=="__main__":
    main(*(Path(x) for x in sys.argv[1:]))
