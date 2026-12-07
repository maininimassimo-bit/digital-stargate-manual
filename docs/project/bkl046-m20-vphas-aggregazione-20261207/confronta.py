"""Isolate the two VPHAS+ aggregation operators on identical injection data."""
from hashlib import sha256
import json
from pathlib import Path
import sys


HERE = Path(__file__).resolve().parent
DRIVER = "BKL046-M20-VPHAS-Iniezione-Pixel-20261207/inietta.py"
PARENT = "BKL046-M20-VPHAS-Iniezione-Pixel-20261207/riscontro.json"
PINS = {
    DRIVER: "958cdf98e5f5afd3268d6ce3c7bc27cfa01f556a7453696a4dd3f6acba5b1ee5",
    PARENT: "3ea1300a0ed3c7e49d0b33780be816d6b68857fa251d384a91789fd70619d39b",
    "protocollo.json": "6adfd0c9e8daef47b034c92026fdb23014228fdaee5dd84655fcbaA2ae529f5c".lower(),
}


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def pinned(base, name):
    raw = (base / name).read_bytes()
    need(sha256(raw).hexdigest() == PINS[name], "SOURCE:" + name)
    return raw


def adapt(source):
    def swap(original, replacement):
        nonlocal source
        need(source.count(original) == 1, "PINNED_SOURCE_HOOK:" + original)
        source = source.replace(original, replacement)

    swap("cell = np.nanmedian(np.where(good,array,np.nan),axis=1)",
         "cell = native_operator(np.where(good,array,np.nan),axis=1)")
    swap("return np.nanmedian(np.where(member_index>=0,for_group,np.nan),axis=1)",
         "return coarse_operator(np.where(member_index>=0,for_group,np.nan),axis=1)")
    swap("need(np.array_equal(nb,data[:,3]) and np.array_equal(r,data[:,4]),",
         "need(variant != 'medianMedian' or (np.array_equal(nb,data[:,3]) and np.array_equal(r,data[:,4])),")
    swap("need(np.allclose([coef[-1] for coef in fixed],",
         "need(variant != 'medianMedian' or np.allclose([coef[-1] for coef in fixed],")
    swap('row = dict(quadrant=group,widthZtfPixels=width,shape=index,amplitudeNbAdu=amplitude,',
         'row = dict(aggregation=variant,quadrant=group,widthZtfPixels=width,shape=index,amplitudeNbAdu=amplitude,')
    begin = source.index("        nb, r = aggregate")
    end = source.index("\n    scope = ", begin)
    body = source[begin:end]
    loops = """        operators = {"median": np.nanmedian, "mean": np.nanmean}
        for entry in ablation_protocol["variants"]:
            variant = entry["id"]
            native_operator = operators[entry["nativeSamples"]]
            coarse_operator = operators[entry["ztfCellsWithinShassa"]]
"""
    source = source[:begin] + loops + "\n".join("    "+line if line else "" for line in body.split("\n")) + source[end:]
    swap("len(cases)==288", "len(cases)==1152")
    return source


def main(root, work, assets):
    protocol = json.loads(pinned(HERE,"protocollo.json"))
    parent = json.loads(pinned(root,PARENT))
    need(protocol["parentInjectionReportSha256"] == PINS[PARENT]
         and protocol["supportFrozen"] and len(protocol["variants"]) == 4, "PROTOCOL")
    driver = root/DRIVER
    scope = dict(__name__="m20_vphas_aggregation", __file__=str(driver), ablation_protocol=protocol)
    exec(compile(adapt(pinned(root,DRIVER).decode("utf-8-sig")),str(driver),"exec"),scope)
    actual = scope["main"](root,work,assets)
    cases = {item["id"]:[] for item in protocol["variants"]}
    for entry in actual.pop("cases"):
        mode = entry.pop("aggregation")
        cases[mode].append(entry)
    need(cases["medianMedian"] == parent["cases"] and
         actual["bandSupport"] == parent["bandSupport"],"PARENT_REPLAY")
    identifiers = ("quadrant","widthZtfPixels","shape","amplitudeNbAdu","continuum","leakage","coarseSupport","status")

    def support_signature(rows):
        return [tuple(row[k] for k in identifiers) for row in rows]

    reference = support_signature(cases["medianMedian"])
    need(all(support_signature(rows) == reference for rows in cases.values()), "SUPPORT_CHANGED")
    need(max(row["nativeAggregationOnlyNormalizedL2Error"] for row in cases["meanMean"]
             if row["status"] == "MEASURED") <= protocol["linearityTolerance"], "LINEARITY")
    return dict(schema="BKL046_M20_VPHAS_AGGREGATION_ABLATION_V1",pins=PINS,
                protocol=protocol, cases=cases, bandSupport=actual["bandSupport"],
                linearlyAggregatedSkyRobustnessQualified=False,
                scientificClosures=0,nativeExecutions=0)


if __name__ == "__main__":
    report=main(Path(sys.argv[1]),Path(sys.argv[2]),Path(sys.argv[3]))
    with Path(sys.argv[4]).open("x", encoding="utf-8",newline="\n") as stream:
        json.dump(report,stream,sort_keys=True,indent=2,allow_nan=False)
        stream.write("\n")
