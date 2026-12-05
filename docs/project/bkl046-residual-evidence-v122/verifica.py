"""Recompute held-out errors and compare all models on the same r10 support."""
from collections import defaultdict
from hashlib import sha256
import json
from math import fsum,isclose
from pathlib import Path
from statistics import median
import sys

MODEL="ed7d47df329495487af49a2ac354f9a7f1281716ba21ccce1c4e995abe8cbe58"
APERTURE="5408d94a2a530b111fd2953cd1789b8f3a6f69a2ae6fe8a4266cacc221b9e4ab"


def pin(raw):
    return sha256(raw).hexdigest()


def main(root,deps,previous,apertures,model):
    sys.path.insert(0,str(deps))
    import numpy as np
    from numpy.polynomial.legendre import leggauss

    summary=(root/"riepilogo.json").read_bytes()
    saved=(root/"predizioni.json").read_bytes()
    assert summary==(root/"replay"/"riepilogo.json").read_bytes()
    assert saved==(root/"replay"/"predizioni.json").read_bytes()
    report=json.loads(summary)
    assert pin(saved)==report["detailsSha256"]
    prior_raw=(previous/"riepilogo.json").read_bytes()
    assert pin(prior_raw)=="759d423f590f25c017d1861155e850a34d6dda40d3f6e328112455b28d5cc98e"
    prior=json.loads(prior_raw)
    prediction=(previous/"predizioni.json").read_bytes()
    assert pin(prediction)==prior["detailsSha256"]
    aperture_raw=apertures.read_bytes()
    assert pin(aperture_raw)==APERTURE
    ap=json.loads(aperture_raw)
    centers={row["file"]:row["center"] for row in ap["rows"] if "center" in row}
    source=model.read_bytes()
    assert pin(source)==MODEL
    scope={"__name__":"pinned_model"}
    exec(compile(source,str(model),"exec"),scope)
    c=np.arange(-11,12)
    x,w=leggauss(12)
    quadrature=(c[:,None]+x[None,:]/2,w)
    metrics=defaultdict(list)
    check_rows=[]
    ordinals={band:i for i,band in enumerate(("F438W","F606W","F814W"))}
    for row,detail,base,base_fit in zip(report["rows"],json.loads(saved),prior["rows"],
                                        json.loads(prediction),strict=True):
        name=row["file"]
        assert name==detail["file"]==base["file"]==base_fit["file"]
        assert detail["measuredWingElectrons"]==base_fit["observedWingElectrons"]
        seconds=detail["exposureSeconds"]
        assert seconds==base_fit["exposureSeconds"]
        measured=fsum(detail["measuredWingElectrons"])
        ee=ap["eeFractions"]["10"][ordinals[row["band"]]]
        reference=base["calSpecRate"]
        assert row["catalogReferenceRate"]==reference
        center=np.array(centers[name])
        support=np.rint(center).astype(int)
        a,b=np.meshgrid(c+support[0],c+support[1])
        radius=((a-center[0])**2+(b-center[1])**2).ravel()
        full=radius<=100
        wing=full&(radius>16)
        result={"file":name,"band":row["band"],
                "observedAperture":base["measuredR10Rate"]/ee/reference-1}
        for code in ("standard","focus"):
            predicted=detail[code]["wingElectrons"]
            assert len(predicted)==len(detail["measuredWingElectrons"])
            difference=fsum(predicted)/measured-1
            assert isclose(difference,row[code]["relativeWingFluxError"],abs_tol=1e-12,rel_tol=0)
            relative=detail[code]["r10Electrons"]/seconds/ee/reference-1
            assert isclose(relative,row[code]["r10CorrectedRelativeToCalSpec"],abs_tol=1e-12,rel_tol=0)
            result[code]=dict(relativeWing=difference,relativeR10Corrected=relative)
        for code in ("circular","elliptic"):
            answer=scope["fractions"](*base_fit[code]["psf"],quadrature)
            total=base[code]["totalRate"]
            recreated=(total*seconds*answer[wing]).tolist()
            assert len(recreated)==len(base_fit[code]["predictedWingElectrons"])
            assert all(isclose(a,b,abs_tol=1e-9,rel_tol=1e-12)
                       for a,b in zip(recreated,base_fit[code]["predictedWingElectrons"],strict=True))
            result[code]=dict(relativeWing=fsum(recreated)/measured-1,
                              relativeR10Corrected=float(total*answer[full].sum()/ee/reference-1))
        check_rows.append(result)
        metrics[row["band"]].append(result)
    assert len(check_rows)==20
    final={}
    for band,rows in sorted(metrics.items()):
        final[band]={"exposures":len(rows),"observedR10MedianAbs":median(abs(row["observedAperture"]) for row in rows)}
        for code in ("circular","elliptic","standard","focus"):
            final[band][code]=dict(medianAbsWing=median(abs(row[code]["relativeWing"]) for row in rows),
                 medianAbsR10CalSpec=median(abs(row[code]["relativeR10Corrected"]) for row in rows))
            if code in ("standard","focus"):
                for key,value in final[band][code].items():
                    assert isclose(value,report["byBand"][band][code][key],abs_tol=1e-12,rel_tol=0)
    verified=dict(reportSha256=pin(summary),byteIdenticalReplay=True,matchedSupportVerified=True,
        exposures=20,visits=4,identicalR10DefinitionForAllModels=True,byBand=final,
        rows=check_rows,scientificClosure=False,nativeExecutions=0)
    with (root/"verifica.json").open("x",encoding="ascii") as stream:
        json.dump(verified,stream,sort_keys=True,indent=2)
    print(json.dumps(dict(byBand=final,verificationSha256=pin((root/"verifica.json").read_bytes()))))


if __name__=="__main__":
    main(*map(Path,sys.argv[1:]))
