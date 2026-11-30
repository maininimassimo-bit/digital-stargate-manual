from hashlib import sha256
from itertools import product
import json
from math import hypot,isclose
from pathlib import Path
from statistics import median
import sys


def quantiles(values):
    values=sorted(values)
    x=.9*(len(values)-1)
    index=int(x)
    return dict(median=median(values),p90=values[index]+(x-index)*(values[index+1]-values[index]),
                maximum=values[-1])


def main(root):
    plan=json.loads((root/"protocollo.json").read_bytes())
    raw=(root/"riepilogo.json").read_bytes()
    stored=(root/"stima.json").read_bytes()
    report=json.loads(raw)
    assert raw==(root/"replay"/"riepilogo.json").read_bytes()
    assert stored==(root/"replay"/"stima.json").read_bytes()
    assert sha256(stored).hexdigest()==report["detailsSha256"]
    locations=[n/10 for n in plan["gridPositionTenths"]]
    shapes=[(1.,0.),*product(plan["templateAspects"],plan["templateOrientationsDegrees"])]
    candidates=list(product(plan["profiles"],plan["widthsPixels"],shapes,locations,locations))
    assert len(candidates)==report["templates"]==13068
    detail=json.loads(stored)
    assert len(detail)==48 and len(report["results"])==24
    counts={}
    for scene,a,b in zip(report["results"],detail[::2],detail[1::2],strict=True):
        group=counts.setdefault(scene["sourceElectrons"],dict(scenes=0,centroidImproved=0,
            centroidWorsened=0,fluxImproved=0,fluxWorsened=0))
        group["scenes"]+=1
        for entry,model in ((a,"circular"),(b,"elliptic")):
            assert entry["mode"]==model
            assert all(entry[k]==scene[k] for k in ("truthProfile","truthGeometry","phase","sourceElectrons"))
            assert len(entry["fluxEstimates"])==len(entry["candidateIndices"])==256
            picked=[candidates[i] for i in entry["candidateIndices"]]
            assert model=="elliptic" or all(v[2][0]==1 for v in picked)
            centroid=[hypot(v[-2]-entry["phase"][0],v[-1]-entry["phase"][1]) for v in picked]
            flux=[abs(value/entry["sourceElectrons"]-1) for value in entry["fluxEstimates"]]
            for key,values in (("centroidErrorPixels",centroid),("integratedFluxAbsoluteFraction",flux)):
                for tag,value in quantiles(values).items():
                    assert isclose(value,scene[model][key][tag],abs_tol=1e-12,rel_tol=0)
            assert scene[model]["usesNonCircularTemplate"]==sum(v[2][0]<1 for v in picked)
        for kind,label in (("centroid","centroidErrorPixels"),("flux","integratedFluxAbsoluteFraction")):
            delta=scene["elliptic"][label]["p90"]-scene["circular"][label]["p90"]
            group[kind+"Improved"]+=delta< -1e-12
            group[kind+"Worsened"]+=delta>1e-12
    result=dict(reportSha256=sha256(raw).hexdigest(),pairedSimulations=24*256,
                modelEstimatesVerified=48*256,byteIdenticalReplay=True,diagnostics=counts,
                scientificClosure=False,independentAstronomicalCases=0)
    with (root/"verifica.json").open("x",encoding="ascii") as stream:
        json.dump(result,stream,sort_keys=True,indent=2)
    print(json.dumps(result))


if __name__=="__main__":
    main(Path(sys.argv[1]))
