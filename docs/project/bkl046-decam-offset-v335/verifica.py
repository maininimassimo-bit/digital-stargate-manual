from hashlib import sha256
import json
from math import sqrt, isfinite
from pathlib import Path
from statistics import median
import sys

here = Path(__file__).parent
sources = {
    "delve": "BKL046-DECam-DELVE-g-r-v328",
    "xp": "BKL046-DECam-XP-g-r-v327",
    "photometry": "BKL046-DECam-cromatico-g-r-v325",
}

def load(path,pin):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != pin:
        raise ValueError(f"{path.name} hash differs")
    return json.loads(raw)

def metric(values):
    if not values:
        return None
    if not all(map(isfinite,values)):
        raise ValueError("Non-finite residual")
    return {"n":len(values),"median":median(values),
            "rms":sqrt(sum(x*x for x in values)/len(values)),
            "maxAbs":max(map(abs,values))}

def transfer(rows, method):
    tested = []
    for row in rows:
        train = [r for r in rows if r["exposure"] != row["exposure"] and r["star"] != row["star"]]
        if len({r["exposure"] for r in train}) < 2:
            continue
        offset = median(r["residual"][method] for r in train)
        tested.append({"exposure":row["exposure"],"star":row["star"],"offset":offset,
                       "trainCount":len(train),"raw":row["residual"][method],
                       "adjusted":row["residual"][method]-offset})
    return {"tested":tested,"raw":metric([x["raw"] for x in tested]),
            "adjusted":metric([x["adjusted"] for x in tested])}

def main(plan_pin,out):
    plan = load(here/"protocollo.json",plan_pin)
    summary = {k:load(Path("O:/")/v/"riscontro.json",plan["inputPins"][k]) for k,v in sources.items()}
    maps = [{(p["field"],p["ccd"]):p for p in summary[k]["pairs"]} for k in ("photometry","xp","delve")]
    phot, xp, delve = maps
    if not (set(phot)==set(xp)==set(delve)):
        raise ValueError("Exposure pairs differ from frozen cohort")
    buckets = {}
    for key in sorted(phot):
        field,ccd = key
        for star in phot[key]["stars"]:
            sid = star["sourceId"]
            if sid not in delve[key]["starResults"]:
                continue
            prior = delve[key]["starResults"][sid]
            catalogue = summary["delve"]["fields"][field]["matches"][sid]["row"]
            for band in "gr":
                exp = xp[key]["header"][band]["EXPNUM"]
                if band in prior["overlapBands"]:
                    continue
                methods = star["estimators"][band]
                if set(methods) != set(plan["estimators"]):
                    raise ValueError("Unexpected aperture estimator")
                mags = {k:methods[k]["instrumentalMag5"]+xp[key]["header"][band]["MAGZERO"]
                        for k in plan["estimators"]}
                spread = max(mags.values())-min(mags.values())
                dref = catalogue[f"mag_psf_{band}"]
                got = mags["fixed-0"]-dref
                if abs(got-prior["residual"][band]) > 1e-12:
                    raise ValueError("Frozen fixed-0 comparison differs")
                references = {"DELVE":dref}
                if field=="NGC1291" or field=="NGC 1291":
                    s = summary["xp"]["synthetic"].get(sid)
                    if s is not None:
                        references["GaiaXP_shared"] = s["reference"]["ab"][band]
                        references["DELVE_shared"] = dref
                for ref,mag in references.items():
                    buckets.setdefault((field,band,ref),[]).append({
                        "exposure":exp,"star":sid,"apertureRangeMag":spread,
                        "residual":{k:x-mag for k,x in mags.items()}
                    })
    outrows = []
    for (field,band,ref), rows in sorted(buckets.items()):
        if len({(r["exposure"],r["star"]) for r in rows}) != len(rows):
            raise ValueError("Duplicate exposure/star observation")
        methods={k:{"allRaw":metric([r["residual"][k] for r in rows]),
                    "byExposure":{str(e):metric([r["residual"][k] for r in rows if r["exposure"]==e])
                                  for e in sorted({r["exposure"] for r in rows})},
                    "heldOut":transfer(rows,k)} for k in plan["estimators"]}
        outrows.append({"field":field,"band":band,"reference":ref,
                        "exposures":len({r["exposure"] for r in rows}),"uniqueStars":len({r["star"] for r in rows}),
                        "apertureRange":metric([r["apertureRangeMag"] for r in rows]),"methods":methods})
    result = {"schema":"BKL046_DECAM_MAGZERO_OFFSET_DIAGNOSTIC_RESULT_V1","planSha256":plan_pin,
              "groups":outrows,"scientificClosures":0,"pixInsightStarted":False}
    raw = (json.dumps(result,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    with Path(out).open("xb") as f:
        f.write(raw)
    print(sha256(raw).hexdigest())

if __name__=="__main__":
    main(*sys.argv[1:])