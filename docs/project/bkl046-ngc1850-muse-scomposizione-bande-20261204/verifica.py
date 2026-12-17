"""Identify which measured band ratios contribute to the archived NGC 1850 colour change."""
from hashlib import sha256
import json
from math import expm1, isclose, log
from pathlib import Path
from statistics import median
import sys

BLUE, MIDDLE, RED="F502N","F656N","F673N"
TARGET, COMPANION="4661271076597871488","4661271072268077952"
PIN_WINDOWS="c64bf4b4442a850891bb90120e2be21f6b98364c11c252738ebcdbc5b6159ccc"
PIN_EXTENDED="1b15e5c6c36203dcca47feb28052237910966f9f0503e63b76cac7a5cdf73ce5"


def load(path,pin):
    raw=Path(path).read_bytes()
    if sha256(raw).hexdigest()!=pin:
        raise ValueError(f"Pin differs for {Path(path).name}")
    return json.loads(raw)


def bounds(values):
    rows=list(values)
    return dict(minimum=min(rows),median=median(rows),maximum=max(rows))


def calculate(catalog,extended):
    digital=catalog["counts"]
    visits={row["product"]:row for row in extended["rows"]}
    reference,=set(digital)-set(visits)
    if len(visits)!=3:
        raise ValueError("Historical visit set changed")
    records=[]
    for visit in catalog["visits"]:
        product=visit["product"]
        results=[]
        historical=visits[product]
        if historical["midUtc"]!=visit["midUtc"]:
            raise ValueError("Visit date differs")
        for model,expected in historical["comparedTo20210206"].items():
            parts={}
            for state in ("full","wide"):
                def log_ratio(pid, band):
                    def counts(source):
                        sample=digital[pid][source][model][band]
                        return sample["full"] if state=="full" else sample["replaced"][state]
                    return log(counts(TARGET)/counts(COMPANION))
                differences={band:log_ratio(product,band)-log_ratio(reference,band)
                             for band in (BLUE,MIDDLE,RED)}
                rgb=differences[RED]-differences[BLUE]
                rm=differences[RED]-differences[MIDDLE]
                mb=differences[MIDDLE]-differences[BLUE]
                if not isclose(rgb,rm+mb,abs_tol=1e-14):
                    raise ValueError("F656N decomposition failed")
                field="full" if state=="full" else "bothWindowsReplaced"
                check=visit["byWindow"]["wide"][model][field]
                if not isclose(expm1(rgb),check,abs_tol=1e-12):
                    raise ValueError("Did not replay archived window measurement")
                if state=="full" and not isclose(expm1(rgb),expected,abs_tol=4e-6):
                    raise ValueError("Did not replay same-model HST comparison input")
                parts[state]=dict(pairRatioChanges={k:expm1(v) for k,v in differences.items()},
                                  colorChangeRedBlue=expm1(rgb),
                                  logTerms={"redMinusF656N":rm,"F656NMinusBlue":mb},
                                  redLogMagnitudeLarger=abs(differences[RED])>abs(differences[BLUE]))
            results.append(dict(model=model,**parts))
        totals={}
        for state in ("full","wide"):
            totals[state]=dict(ratioChangeByBand={k:bounds(x[state]["pairRatioChanges"][k] for x in results)
                                                   for k in (BLUE,MIDDLE,RED)},
                               redLogMagnitudeLargerCount=sum(row[state]["redLogMagnitudeLarger"] for row in results),
                               count=len(results),
                               redMinusF656N=bounds(row[state]["logTerms"]["redMinusF656N"] for row in results),
                               F656NMinusBlue=bounds(row[state]["logTerms"]["F656NMinusBlue"] for row in results))
        records.append(dict(midUtc=visit["midUtc"],product=product,models=results,summary=totals))
    return dict(schema="BKL046_NGC1850_MUSE_BAND_COMPONENTS_V1",reference=reference,
                targets=[TARGET,COMPANION],bandStudySha256=PIN_WINDOWS,
                historicalSameModelVerified=True,records=records,independentReferenceQualified=False,
                scientificClosures=0,nativeExecutions=0)


if __name__=="__main__":
    root,out=map(Path,sys.argv[1:])
    a=load(root/"BKL046-NGC1850-MUSE-finestre-coppia-20261203/riscontro.json",PIN_WINDOWS)
    b=load(root/"BKL046-NGC1850-MUSE-visite-estese-20261203/riscontro-spettri.json",PIN_EXTENDED)
    result=calculate(a,b)
    with out.open("x",encoding="utf-8",newline="\n") as f:
        json.dump(result,f,sort_keys=True,allow_nan=False,indent=2)
        f.write("\n")
    print(json.dumps({row["midUtc"]:row["summary"]["full"] for row in result["records"]},sort_keys=True))