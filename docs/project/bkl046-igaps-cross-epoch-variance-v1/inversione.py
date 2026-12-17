"""Score the reverse epoch transfer on the exact frozen 2013 calibration draws."""
from hashlib import sha256
import json
from math import isclose
from pathlib import Path
from statistics import median
import sys

INPUTS = {
    "reference":"5d2ab10382bcb767137824f4cca33c0f5c0e454ccb9ea9d9aae7571827e6df7f",
    "tiles2013":"24d8502865c24f5cf8c23490036ca9837a323fcb7255999b77481e8cdd5d5402",
    "draws2013":"3113ef5864bf4e1aea867a4b5aba12423101681ab875bef2c68a0ed2efe1aafe",
}
FIELDS = ("7299","7585","2127","3079")


def load(path, expected):
    raw=path.read_bytes()
    assert sha256(raw).hexdigest()==expected
    return json.loads(raw)


def covariance_source(values):
    marginal=[(v["varA"]+v["varB"])/2 for v in values]
    core=median(marginal)
    fraction=median(v["cross"]/m for v,m in zip(values,marginal,strict=True))
    assert core>0 and -1<fraction<1
    return core*(1-fraction)


def key(row):
    return (row["ccd"],*row["center"])


def main(root, previous, source):
    priors = load(source,INPUTS["reference"])["fieldMeasurements"]
    models = {epoch:{size:covariance_source([t["apertures"][str(size)] for t in
                  priors[f"0834-{epoch}"]["tiles"]]) for size in (1,7)} for epoch in (2003,2013)}
    old = load(previous/"riscontro.json",INPUTS["draws2013"])
    measured=load(previous/"riscontro-input.json",INPUTS["tiles2013"])["fieldMeasurements"]
    mapped = {field:{key(t):t for t in measured[field]["tiles"]} for field in FIELDS}
    panels = {field:{tuple(row["tile"]):row["samples"] for row in old["replays"] if row["field"]==field}
              for field in FIELDS}
    result=[]
    for row in old["scores"]:
        if (row["aperture"],row["budget"])!=(7,4):
            continue
        field=row["field"]
        rows=[]
        for old_tile in row["details"]:
            k=tuple(old_tile["tile"])
            draws=panels[field][k]
            assert len(draws)==12 and all(len(group)==12 for group in draws)
            tiles = mapped[field]
            truth=tiles[k]["apertures"]["7"]["difference"]
            assert truth==old_tile["truth"]
            local=[median(tiles[tuple(t)]["apertures"]["1"]["difference"] for t in group[:4])
                   for group in draws]
            values={}
            for epoch in (2003,2013):
                model=models[epoch]
                values[f"transfer{epoch}"]=abs(model[7]/truth-1)
                values[f"scaleAtOne{epoch}"]=median(abs(model[7]*(s/model[1])/truth-1) for s in local)
            assert isclose(values["transfer2013"],old_tile["error"]["transferred"],abs_tol=1e-14)
            assert isclose(values["scaleAtOne2013"],old_tile["error"]["scaleAtOne"],abs_tol=1e-14)
            values["localPerAperture"]=old_tile["error"]["localPerAperture"]
            rows.append(values)
        errors={mode:median(t[mode] for t in rows) for mode in rows[0]}
        result.append({"field":field,"scored":len(rows),"medianAbsoluteRelativeErrors":errors})
    assert {row["field"] for row in result}==set(FIELDS) and sum(row["scored"] for row in result)==1948
    report={"schema":"BKL046_IGAPS_EPOCH_TRANSFER_REVERSE_V1","axis":"NOISE_FLUX/3",
            "inputSha256":INPUTS,"sourceField":"0834","targetEpoch":2013,
            "aperture":7,"localCalibrators":4,"sameDraws":True,"rows":result,
            "scientificClosure":False}
    raw=(json.dumps(report,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    with (root/"inversione.json").open("xb") as out:
        out.write(raw)
    assert (root/"inversione.json").read_bytes()==raw
    print(raw.decode())


if __name__=="__main__":
    main(*map(Path,sys.argv[1:]))
