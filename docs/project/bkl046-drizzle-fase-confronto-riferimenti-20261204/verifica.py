"""Join existing Drizzle phase pairs to the portable assets for native follow-up."""
from hashlib import sha256
import json
from math import hypot, isclose
from pathlib import Path
from statistics import median
import sys

FILES = {
    "orion": ("BKL046-Orion-Drizzle-registro-e-flusso-20261204/riscontro.json",
              "b175eb1d9121d939cf18c2912f76233a8730cd111590c4f34d36e44b6c2832f1"),
    "n11b": ("BKL046-N11B-Drizzle-registro-e-flusso-20261204/riscontro.json",
             "b3e83ee2f75becc6b87586f90d08a4907dd687ab3f565111da71a296f2f6d10f"),
    "orion_assets": ("BKL046-Orion-Drizzle-riferimento-nativo-20261204/piano-riferimento.json",
                     "ecdea506926ed92ad2a55a8b92fba15c585ff426a1b2d055ecbe2178457de368"),
    "n11b_assets": ("BKL046-N11B-Drizzle-ingressi-PixInsight-20261204/piano.json",
                    "526780857f57a2593fa44ca4a11d6f92482f25a3b45c8fc01c3a4618280bbc92"),
}


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def geometry(row):
    return row["radius"],row["pixfrac"],row["scale"]


def matched(value):
    return abs(value[0]-value[1]) <= 1e-10


def summarize(rows, field, orion_assets, n11b_assets):
    groups = {}
    for row in rows:
        key_id = (row["root"], tuple(row["anchor"])) if field == "orion" else (row["file"],row["band"])
        key = key_id+(row["variant"],)+geometry(row)
        phases = groups.setdefault(key,{})
        need(row["phase"] not in phases,"DUPLICATE_PHASE")
        phases[row["phase"]]=row

    result=[]
    for key, phases in sorted(groups.items()):
        need(set(phases)=={0.0,0.5},"UNPAIRED_PHASE")
        a,b = (phases[x] for x in (0.0,0.5))
        need(a["complete"] and b["complete"] and all(a["support"].values())
             and all(b["support"].values()),"INCOMPLETE_SUPPORT")
        need(a["offsetArcsec"]==b["offsetArcsec"] and matched((a["detectorChangePp"],b["detectorChangePp"])),
             "INCONSISTENT_INPUT_PHASE")
        effects = [r["gridPhaseInteractionPp"] for r in (a,b)]
        uncertainty = [2*r["quadratureCheckPp"] for r in (a,b)]
        need(all(isclose(row["translationGridChangePp"]-row["fixedGridChangePp"],effect,abs_tol=1e-10)
                 for row,effect in zip((a,b),effects,strict=True)), "INTERACTION_VALUE")
        retained = min(abs(v)-u for v,u in zip(effects,uncertainty,strict=True))
        reversal = effects[0]*effects[1]<0 and retained>0
        record = {"source":key[0],"variant":key[2],"geometry":list(key[3:]),
                  "offsetArcsec":hypot(*a["offsetArcsec"]),"interactionPp":effects,
                  "resolutionMarginPp":uncertainty,"reversalWithMargin":reversal,
                  "minimumAbsoluteAfterMarginPp":retained,
                  "detectorChangePp":a["detectorChangePp"]}
        if field=="orion":
            record["anchor"]=key[1]
            record["band"]="f658n"
            mask = [orion_assets.get((key[0],key[1],*key[3:],p)) for p in (0.0,0.5)]
            record["portableCropAvailable"] = all(value is not None for value in mask)
            record["portableDqInsensitiveAtBothPhases"]=mask==[True,True]
        else:
            record["band"]=key[1]
            prefix=(key[0].removesuffix("_flc.fits"),*key[3:])
            exact=[n11b_assets.get((*prefix,p)) for p in (0.0,0.5)]
            if None not in exact and key[2]=="measuredCentroid":
                for planned in exact:
                    need(all(matched(pair) for pair in zip(
                        planned["fixedGridApertureOffsetArcsec"],a["offsetArcsec"],strict=True)),
                        "N11B_NATIVE_PLAN_OFFSET")
                difference=max(abs(planned["exactWcsDifferencePp"]-observed)
                               for planned,observed in zip(exact,effects,strict=True))
                need(difference<=0.001,"N11B_NATIVE_PLAN_DIVERGENCE")
                record["portableExactPair"]=True
                record["portableReferenceDifferenceMaxPp"]=difference
            else:
                record["portableExactPair"]=False
        result.append(record)
    return result


def pack(records):
    med=median(abs(r["interactionPp"][1]-r["interactionPp"][0]) for r in records)
    candidates=sorted((r for r in records if r["reversalWithMargin"]),
                      key=lambda r:r["minimumAbsoluteAfterMarginPp"],reverse=True)
    return {"pairs":len(records),"reversalWithMargin":len(candidates),
            "medianAbsolutePhaseDifferencePp":med,
            "maxResolutionMarginPp":max(u for r in records for u in r["resolutionMarginPp"]),
            "topReversal":candidates[0] if candidates else None,
            "bestPortable":next((r for r in candidates if r.get("portableExactPair")
                                 or r.get("portableDqInsensitiveAtBothPhases")),None)}


def main():
    root,out=map(Path,sys.argv[1:])
    loaded={}
    for name,(path,pin) in FILES.items():
        raw=(root/path).read_bytes()
        need(sha256(raw).hexdigest()==pin,f"INPUT_PIN:{name}")
        loaded[name]=json.loads(raw)
    orion={}
    for item in loaded["orion_assets"]["rows"]:
        anchor=tuple(item["anchor"+dim] for dim in ("Extension","X","Y"))
        for row in item["rows"]:
            key=(item["root"],anchor,*geometry(row),row["phase"])
            need(key not in orion,"DUPLICATE_ORION_ASSET")
            orion[key]=row["noMaskBridgeEligible"]
    n11b={}
    for row in loaded["n11b_assets"]["cases"]:
        key=(row["source"],row["radiusArcsec"],row["pixfrac"],row["scaleArcsec"],row["phase"])
        need(key not in n11b,"DUPLICATE_N11B_ASSET")
        n11b[key]=row

    o=summarize(loaded["orion"]["rows"],"orion",orion,n11b)
    n=summarize(loaded["n11b"]["rows"],"n11b",orion,n11b)
    need(len(o)==176 and len(n)==64,"PHASE_CENSUS")
    categories={}
    for field,rows in (("orion",o),("n11b",n)):
        for band,variant in sorted({(r["band"],r["variant"]) for r in rows}):
            scope=[r for r in rows if r["band"]==band and r["variant"]==variant]
            categories[f"{field}:{band}:{variant}"]=pack(scope)
    result={"schema":"BKL046_DRIZZLE_PHASE_PAIR_SELECTION_V1",
            "inputs":FILES,"comparisons":categories,
            "marginDefinition":"Twice the local change from 48 to 96 subdivisions; numerical sensitivity proxy, not a physical uncertainty bound.",
            "orionPortableMeaning":"Portable crops and a no-mask screen exist; plan omits the particular translated sidecar for this comparison.",
            "n11bPortableMeaning":"Matched measured-centroid offsets in the eight-case portable plan, with reference contrast within 0.001 pp.",
            "nativeExecutions":0,"scientificClosures":0}
    with out.open("x",encoding="utf-8",newline="\n") as f:
        print(json.dumps(result,sort_keys=True,indent=2,allow_nan=False),file=f)
    for name,row in categories.items():
        print(name,row["pairs"],row["reversalWithMargin"],row["medianAbsolutePhaseDifferencePp"])


if __name__=="__main__":
    main()
