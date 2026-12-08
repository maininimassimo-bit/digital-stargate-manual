"""Use the observed MUSE core width as a fixed blur scale for diffuse comparisons."""
from hashlib import sha256
import json
from math import exp,log,sqrt
from pathlib import Path
from statistics import median
import sys

PIN = "8bf3ec7735aba80c188a806eced16d16341631669fdf580df59034b7350a0e6f"


def read(path, expected):
    data = path.read_bytes()
    if sha256(data).hexdigest() != expected:
        raise ValueError(f"SOURCE_PIN: {path}")
    return data


def main(runtime,cubes,baseline,spatial,angular,parent,strip,held,output):
    policy=json.loads(read(Path(__file__).with_name("protocollo.json"),PIN))
    cores=json.loads(read(held,policy["heldCoresSha256"]))
    before=json.loads(read(strip/"riscontro.json",policy["stripReportSha256"]))
    read(strip/"protocollo.json",policy["stripProtocolSha256"])
    width_samples=[row["priorPooled"]["gaussianFwhmArcsec"] for row in cores["rows"] if row["agreesWithPrior"]]
    assert len(width_samples)==4 and cores["heldSpectralCriterionMet"] and before["trainTestStencilsDisjoint"]
    sigma=median(width_samples)/sqrt(8*log(2))
    code=read(strip/"misura.py",policy["stripCodeSha256"]).decode()

    def fixed_reader(reader):
        def read_policy(path, expected):
            data=reader(path,expected)
            if path==parent/"protocollo.json":
                pinned=json.loads(data)
                assert pinned["gaussianSigmaArcsec"]==[0.5,0.75,1.0]
                pinned["gaussianSigmaArcsec"]=[sigma]
                return json.dumps(pinned).encode()
            return data
        return read_policy

    anchor='    context["compare"]=evaluate'
    assert code.count(anchor)==1
    code=code.replace(anchor,anchor+'\n    context["read"]=fixed_reader(context["read"])')
    scope=dict(__file__=str(strip/"misura.py"),__name__="m8_strip",fixed_reader=fixed_reader)
    exec(compile(code,scope["__file__"],"exec"),scope)
    draft=output.with_suffix(".fixed.json")
    scope["main"](runtime,cubes,baseline,spatial,angular,parent,draft)
    after=json.loads(draft.read_bytes())
    assert after["gaussianSigmaArcsec"]==[sigma] and after["trainTestStencilsDisjoint"]
    comparisons=[]
    for past,present in zip(before["pairs"],after["pairs"],strict=True):
        assert (past["left"],past["right"])==(present["left"],present["right"])
        if cores["product"] not in (past["left"],past["right"]):
            continue
        side="Left" if past["left"]==cores["product"] else "Right"
        for pg,cg in zip(past["grids"],present["grids"],strict=True):
            for key in pg.keys()-{"cases"}:
                assert pg[key]==cg[key]
            for a,b in zip(pg["cases"],cg["cases"],strict=True):
                for key in a.keys()-{"models"}:
                    assert a[key]==b[key]
                summary={key:b[key] for key in b.keys()-{"models"}}
                if b["status"]=="EVALUATED":
                    assert a["models"]["identity"]==b["models"]["identity"]
                    coarser=a["models"]["blur"+side]
                    fixed=b["models"]["blur"+side]
                    assert fixed["gain"]==coarser["gain"]==1 and fixed["blur"]["sigmaArcsec"]==sigma
                    summary.update(fixed=fixed, priorTrainingSelected=coarser, identity=b["models"]["identity"])
                comparisons.append(dict(summary,left=past["left"],right=past["right"],phaseArcsec=pg["phaseArcsec"]))
    weights=[exp(-i*i/(2*sigma**2)) for i in range(-2,3)]
    realized_sigma=sqrt(sum(i*i*w for i,w in zip(range(-2,3),weights,strict=True))/sum(weights))
    result=dict(schema="BKL046_M8_MUSE_STELLAR_SCALE_DIFFUSE_SENSITIVITY_V1",protocolSha256=PIN,comparisons=comparisons,
                product=cores["product"],stellarFwhmArcsec=width_samples,fixedSigmaArcsec=sigma,
                realizedDiscreteSigmaArcsec=realized_sigma,diffusePsfVerified=False,
                trainTestStencilsDisjoint=True,nativeExecutions=0,scientificClosures=0)
    with output.open("x",encoding="utf-8",newline="\n") as f:
        json.dump(result,f,indent=2,sort_keys=True,allow_nan=False)
        f.write("\n")


if __name__=="__main__":
    main(*(Path(value) for value in sys.argv[1:]))