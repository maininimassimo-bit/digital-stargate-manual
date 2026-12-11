"""Recompute the reported metrics from candidate IDs and estimates."""
from hashlib import sha256
from itertools import product
import json
from math import hypot,isclose
from pathlib import Path
from statistics import median
import sys


def check(q):
    values=sorted(q)
    x=.9*(len(values)-1)
    i=int(x)
    return dict(median=median(values),p90=values[i]+(x-i)*(values[i+1]-values[i]),maximum=values[-1])


def main(root):
    plan=json.loads((root/"protocollo.json").read_bytes())
    archive=(root/"stima.json").read_bytes()
    summary=json.loads((root/"riepilogo.json").read_bytes())
    assert sha256(archive).hexdigest()==summary["detailsSha256"]
    assert archive==(root/"replay"/"stima.json").read_bytes()
    assert (root/"riepilogo.json").read_bytes()==(root/"replay"/"riepilogo.json").read_bytes()
    grid=[p/10 for p in plan["gridPositionTenths"]]
    catalog=list(product(plan["profiles"],plan["widthsPixels"],grid,grid))
    details=json.loads(archive)
    assert len(catalog)==summary["templates"]==2178
    assert len(details)==48 and len(summary["results"])==24
    aggregates=[]
    for group in plan["sourceElectrons"]:
        subset=[row for row in summary["results"] if row["sourceElectrons"]==group]
        aggregates.append(dict(sourceElectrons=group,scenes=len(subset),
            fluxP90Worse=sum(row["free"]["integratedFluxAbsoluteFraction"]["p90"]>
                            row["fixed"]["integratedFluxAbsoluteFraction"]["p90"]+1e-12 for row in subset),
            centroidP90Worse=sum(row["free"]["centroidErrorPixels"]["p90"]>
                            row["fixed"]["centroidErrorPixels"]["p90"]+1e-12 for row in subset)))
    for result,data in zip(summary["results"],zip(details[::2],details[1::2],strict=True),strict=True):
        for mode,row in zip(("fixed","free"),data,strict=True):
            assert row["mode"]==mode
            assert all(row[k]==result[k] for k in ("profile","width","phase","sourceElectrons"))
            assert len(row["candidateIndices"])==len(row["fluxEstimates"])==256
            picks=[catalog[idx] for idx in row["candidateIndices"]]
            positions=[hypot(x-row["phase"][0],y-row["phase"][1]) for _,_,x,y in picks]
            sources=[abs(v/row["sourceElectrons"]-1) for v in row["fluxEstimates"]]
            for key,values in (("centroidErrorPixels",positions),("integratedFluxAbsoluteFraction",sources)):
                for label,numeric in check(values).items():
                    assert isclose(numeric,result[mode][key][label],rel_tol=0,abs_tol=1e-12)
            metrics=result[mode]
            assert metrics["correctProfile"]==sum(p[0]==row["profile"] for p in picks)
            assert metrics["correctWidth"]==sum(p[1]==row["width"] for p in picks)
            assert metrics["positionBoundary"]==sum(max(abs(p[2]),abs(p[3]))==.5 for p in picks)
            assert metrics["withinPointOnePixel"]==sum(value<=.10000000001 for value in positions)
    result=dict(reportSha256=sha256((root/"riepilogo.json").read_bytes()).hexdigest(),
                verifiedMeasurements=48*256,pairedSimulations=24*256,byteIdenticalReplay=True,
                diagnostics=aggregates,independentAstronomicalCases=0,scientificClosure=False)
    with (root/"verifica.json").open("x",encoding="ascii") as stream:
        json.dump(result,stream,indent=2,sort_keys=True)
    print(json.dumps(result))


if __name__=="__main__":
    main(Path(sys.argv[1]))
