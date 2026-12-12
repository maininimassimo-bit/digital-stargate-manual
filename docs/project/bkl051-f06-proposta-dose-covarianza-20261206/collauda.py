"""Deterministic fixtures for the proposed F06 equal-duration covariance contrast."""
import copy
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys

HERE=Path(__file__).parent
verifier=runpy.run_path(str(HERE/"verifica.py"))
SCHEMA=verifier["SCHEMA"]
evaluate=verifier["evaluate"]


def pin(label):
    return sha256(label.encode("ascii")).hexdigest()


def fixture(mode):
    settings={"instrument":"synthetic-QHY","serial":"FIXTURE-NOT-A-DEVICE","durationUs":"2000000",
              "gain":15,"offset":132,"temperatureSetpointC":"-10","binning":[1,1]}
    series=[]
    for ident in ("synthetic-A","synthetic-B"):
        monitor=pin(ident+"-monitor")
        order=("low","middle","high","high","middle","low")
        centers={"low":10,"middle":20,"high":30}
        darks=[]
        flats=[]

        def pair(tag):
            return {"session":ident,"settings":dict(settings),"monitorSha256":monitor,
                    "frames":[pin(f"{ident}-{tag}-{i}") for i in range(2)]}

        for i in range(2):
            darks.append(pair(f"dark-{i}") | {"dose":["0","0"],
                "covarianceADU2":{"horizontal1":["-22","-18"],"horizontal2":["-44","-40"],"vertical1":["-1","1"]}})
        for i,level in enumerate(order,1):
            x=centers[level]
            sign=-1 if mode=="opposing" and ident=="synthetic-B" else 1
            if mode=="dark-only":
                plus,minus=0,0
            else:
                plus,minus=sign*5*x,-sign*3*x
            flats.append(pair(f"flat-{i}") | {"level":level,"sequence":i,"dose":[str(x-1),str(x+1)],
                "scaling":["0.999","1.001"],"covarianceADU2":{
                    "horizontal1":[str(-20+plus-1),str(-20+plus+1)],
                    "horizontal2":[str(-42+minus-1),str(-42+minus+1)],"vertical1":["-1","1"]}})
        series.append({"id":ident,"monitorSha256":monitor,"darkPairs":darks,"flatPairs":flats})
    return {"schema":SCHEMA,"settings":settings,"monitorDoseUnit":"synthetic-counts","sessions":series}


def main(dst):
    success={}
    for mode,expected in [
        ("monotone",{"horizontal1":"POSITIVE","horizontal2":"NEGATIVE","vertical1":"UNRESOLVED"}),
        ("dark-only",dict.fromkeys(verifier["LAGS"],"UNRESOLVED")),
        ("opposing",dict.fromkeys(verifier["LAGS"],"UNRESOLVED")),
    ]:
        out=evaluate(fixture(mode))
        assert out["monotoneDirectionsAcrossSessions"]==expected
        assert out["scientificClosure"] is out["admissionRequested"] is False
        success[mode]=expected
    errors={}

    def reject(expected, edit):
        changed=copy.deepcopy(fixture("monotone"))
        edit(changed["sessions"])
        try:
            evaluate(changed)
        except ValueError as exc:
            assert str(exc)==expected,(expected,str(exc))
            errors[expected]=True
            return
        raise AssertionError(f"Fixture accepted {expected}")

    reject("ACQUISITION_SETTINGS_DIFFER",lambda s:s[0]["flatPairs"][0]["settings"].update(durationUs="3"))
    reject("SOURCE_FRAME_REUSED",lambda s:s[0]["flatPairs"][1].update(frames=s[0]["flatPairs"][0]["frames"]))
    reject("COUNTERBALANCED_DOSE_ORDER",lambda s:s[0]["flatPairs"][0].update(level="high"))
    reject("MONITOR_BINDING_DIFFERS",lambda s:s[0]["flatPairs"][0].update(monitorSha256=s[1]["monitorSha256"]))
    reject("MONITOR_ORIGINAL_REUSED",lambda s:s[1].update(monitorSha256=s[0]["monitorSha256"]))
    reject("DARK_DOSE_NOT_ZERO",lambda s:s[0]["darkPairs"][0].update(dose=["0","1"]))
    reject("DOSE_BANDS_OVERLAP",lambda s:s[0]["flatPairs"][1].update(dose=["10","21"]))
    reject("INTERVAL_REVERSED",lambda s:s[0]["flatPairs"][0].update(dose=["11","9"]))
    reject("FINITE_VALUES_REQUIRED",lambda s:s[0]["flatPairs"][0].update(scaling=["NaN","1"]))
    result={"schema":"BKL051_F06_EQUAL_DURATION_LAG_DOSE_FIXTURE_V1",
            "verifierSha256":sha256((HERE/"verifica.py").read_bytes()).hexdigest(),
            "positiveRuns":success,"rejections":errors,"sourceFixturesSynthetic":True,
            "endToEndSourceAuthenticationVerified":False,"physicalGainQualified":False,"admissionRequested":False}
    with dst.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(result,f,indent=2,allow_nan=False)
        f.write("\n")


if __name__ == "__main__":
    main(Path(sys.argv[1]))