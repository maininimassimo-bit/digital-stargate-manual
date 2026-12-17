"""Replay Orion calibration and apply the Cygnus leave-one-visit-out rule."""
from hashlib import sha256
import json
from math import log10
from pathlib import Path
from statistics import median
import tempfile
import sys


HERE = Path(__file__).parent
ORION = Path("O:/BKL046-ZTF-Orione-PSF-Zero-Differenziale-20261209")
PAIRS = Path("U:/coordinatore-r4-bkl046/BKL046-ZTF-Orione-Estensione-Angoli-20261209")
CYGNUS = Path("O:/BKL046-ZTF-Cigno-Quarta-PSF-20261209")
AUTHORITY = "5e2e58db56b896a92aef07b7b866792dd9790ac225fbfb628b56e129b51525b1"
WIDTHS = (0.9,1,1.1)


def pinned(path, digest):
    raw = path.read_bytes()
    if sha256(raw).hexdigest()!=digest:
        raise ValueError(f"Pin differs: {path.name}")
    return raw


def magnitude_sum(first, second):
    return -2.5 * log10(10**(-.4*first)+10**(-.4*second))


def replay(plan, orion_assets, stars_engine, m20):
    driver = ORION/"misura.py"
    source = pinned(driver,plan["calibrationSource"]).decode()
    expected = pinned(ORION/"riscontro.json",plan["calibrationReceipt"])
    hook = '    with output.open("x", encoding="utf-8", newline="\\n") as writer:'
    if source.count(hook)!=1:
        raise ValueError("Frozen isolated-star instrumentation boundary differs")
    source = source.replace(hook,'    capture["stars"] = stars\n    capture["observations"] = observations\n'+hook)
    capture = {}
    scope = dict(__file__=str(driver), __name__="orion_calibration_replay",capture=capture)
    exec(compile(source,str(driver),"exec"),scope)
    with tempfile.TemporaryDirectory(prefix="bkl046-orion-replay-visit-transfer-") as directory:
        output = Path(directory)/"calib.json"
        scope["main"](orion_assets,stars_engine,m20,output)
        if output.read_bytes()!=expected:
            raise ValueError("Original calibration receipt did not reproduce byte for byte")
    return json.loads(expected),capture["stars"],capture["observations"]


def details(pairs, calibration, stars, measured):
    visits = calibration["visits"]
    supported = set(pairs["completePairIds"])
    pair_rows = {row["faint"]:row for row in pairs["catalogPairs"] if row["faint"] in supported}
    fit = {(row["visit"],row["faint"]):row["widths"] for row in pairs["fits"] if row["faint"] in supported}
    targets = {row[role] for row in pair_rows.values() for role in ("faint","bright")}
    if len(fit)!=len(visits)*len(supported) or len(pair_rows)!=15:
        raise ValueError("Orion complete observations differ")
    transfer = []
    for fold in calibration["folds"]:
        training, held = fold["trainingIds"],fold["heldIds"]
        if set(training)&set(held) or targets&(set(training)|set(held)):
            raise ValueError("Calibration overlap")
        nominal = {r:median(stars[i]["r"]-measured[r,i][1] for i in training) for r in visits}
        for width in WIDTHS:
            existing = next(row["deltaMag"] for row in fold["models"] if row["width"]==width)
            groups = []
            for target in visits:
                donors = [r for r in visits if r!=target]
                common_donor_zero = median(median(measured[r,i][1]-measured[r,i][width] for r in donors) for i in training)
                if len(donors)!=3 or target in donors:
                    raise ValueError("Target visit leaks into correction")
                isolated = []
                for i in held:
                    base = measured[target,i][width]-stars[i]["r"]+nominal[target]
                    isolated.append(dict(id=i, common=base,withinVisit=base+existing[target],transferred=base+common_donor_zero))
                crowded = []
                for i in sorted(supported):
                    pair = pair_rows[i]
                    key = f"{width:g}"
                    entry = fit[target,i][key]
                    if entry["status"]!="OK" or entry["faintJointMag"] is None or entry["brightJointMag"] is None:
                        raise ValueError("Pair unexpectedly incomplete")
                    f,b = entry["faintJointMag"],entry["brightJointMag"]
                    rf,rb = pair["magnitudes"]
                    base = magnitude_sum(f,b)-magnitude_sum(rf,rb)+nominal[target]
                    crowded.append(dict(id=i,separationArcsec=pair["separation"],common=base,
                                         withinVisit=base+existing[target],transferred=base+common_donor_zero,
                                         contrast=(f-b)-(rf-rb)))
                groups.append(dict(target=target,donors=donors,transferZero=common_donor_zero,
                                   withinVisitZero=existing[target],trainingCount=len(training),heldStars=isolated,pairs=crowded))
            transfer.append(dict(axis=fold["axis"],side=fold["trainingSide"],width=width,byVisit=groups))
    return transfer


def summarize(rows, visits):
    result = []
    for visit in visits:
        for width in WIDTHS:
            groups = [part for row in rows if row["width"]==width for part in row["byVisit"] if part["target"]==visit]
            if len(groups)!=4:
                raise ValueError("Fold roster differs")
            endpoints = {}
            for key, fields in (("pairs",("common","withinVisit","transferred","contrast")),
                                ("heldStars",("common","withinVisit","transferred"))):
                endpoints[key] = dict(countPerFold=sorted({len(row[key]) for row in groups}),
                    medianOfFoldMedianAbsoluteResidual={field:median(median(abs(x[field]) for x in row[key]) for row in groups)
                                                       for field in fields})
            result.append(dict(width=width,target=visit,endpoints=endpoints))
    return result


def compare(cygnus, orion):
    result = []
    for width in (0.9,1.1):
        for label, rows in (("Cygnus",cygnus),("Orion",orion)):
            pairs = {x["target"]:x["endpoints"]["pairs"]["medianOfFoldMedianAbsoluteResidual"] for x in rows if x["width"]==width}
            stars = {x["target"]:x["endpoints"]["heldStars"]["medianOfFoldMedianAbsoluteResidual"] for x in rows if x["width"]==width}
            if len(pairs)!=4 or set(pairs)!=set(stars):
                raise ValueError("Field result roster is incomplete")
            width_nominal = {x["target"]:x["endpoints"]["pairs"]["medianOfFoldMedianAbsoluteResidual"] for x in rows if x["width"]==1}
            result.append(dict(field=label,width=width,
                               pairVisitWinsVsCommon=sum(v["transferred"]<v["common"] for v in pairs.values()),
                               pairVisitWinsVsNominal=sum(v["transferred"]<width_nominal[t]["common"] for t,v in pairs.items()),
                               isolatedVisitWinsVsCommon=sum(v["transferred"]<v["common"] for v in stars.values()),
                               medianPairDeltaVsNominal=median(v["transferred"]-width_nominal[t]["common"] for t,v in pairs.items())))
    return result


def main(args):
    assets, stars_engine, m20, output = args
    plan = json.loads(pinned(HERE/"protocollo.json",AUTHORITY))
    pairs = json.loads(pinned(PAIRS/"riscontro.json",plan["pairReceipt"]))
    cygnus = json.loads(pinned(CYGNUS/"riscontro.json",plan["cygnusReceipt"]))
    if (pairs["completePairs"]!=15 or pairs["fullTransferSupport"] or
            [r["completePairs"] for r in pairs["bySeparation"]]!=[1,4,10] or
            not cygnus["fourVisitInputSupportVerified"] or cygnus["completePairCount"]!=21):
        raise ValueError("Exactly the original cohort and its incomplete support are required")
    calibration, stars, measured = replay(plan,assets,stars_engine,m20)
    if pairs["visited"]!=calibration["visits"] or len(calibration["visits"])!=4:
        raise ValueError("Orion visit roster differs")
    transfer = details(pairs,calibration,stars,measured)
    summary = summarize(transfer,pairs["visited"])
    result = dict(schema=plan["schema"],protocolSha256=AUTHORITY,originalCalibrationReproduced=True,
                  orionCompletePairs=15,orionSeparationCounts=[1,4,10],orionRetainedIsolatedStars=79,
                  orionVisitResults=summary,crossFieldDescriptive=compare(cygnus["fourVisitResults"],summary),
                  pairedMeasurements=transfer,orionTransferSupportMet=False,crossFieldValidated=False,
                  scientificClosures=0,nativeExecutions=0)
    with output.open("x",encoding="utf-8",newline="\n") as writer:
        json.dump(result,writer,sort_keys=True,indent=2,allow_nan=False)
        writer.write("\n")


if __name__ == "__main__":
    main(tuple(Path(arg) for arg in sys.argv[1:]))
