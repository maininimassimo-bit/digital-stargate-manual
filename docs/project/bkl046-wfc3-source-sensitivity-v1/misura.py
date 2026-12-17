from collections import defaultdict
from hashlib import sha256
import json
import math
from pathlib import Path
from random import Random
from statistics import fmean
import sys

ROOT = Path(__file__).resolve().parent
METHODS = ("fixed7", "fixed5", "peak3")
LABELS = ("radialDeltaPixels", "tailFractionDelta")


def read(path, pin):
    raw = Path(path).read_bytes()
    assert sha256(raw).hexdigest() == pin
    return json.loads(raw)


def metrics(rows):
    return tuple(fmean(column) for column in zip(*rows, strict=True))


def pair(row, baseline):
    a, b = row["fixed7"][1], row[baseline][1]
    return a-b, int(a > .25)-int(b > .25)


def percentile(ordered, probability):
    rank = (len(ordered)-1)*probability
    index = int(rank)
    return ordered[index]+(rank-index)*(ordered[index+1]-ordered[index])


def compare(rows, baseline):
    groups = defaultdict(list)
    for exposure, source, data in rows:
        groups[source].append(pair(data,baseline))
    sources = [metrics(groups[key]) for key in sorted(groups)]
    if not sources:
        return None
    pooled = [pair(data,baseline) for _, _, data in rows]
    random = Random(460225)
    runs = [metrics(random.choices(sources,k=len(sources))) for _ in range(4096)]
    columns = [sorted(values) for values in zip(*runs,strict=True)]
    omit = {}
    for exposure in sorted({row[0] for row in rows}):
        retained = defaultdict(list)
        for target, source, data in rows:
            if target != exposure:
                retained[source].append(pair(data,baseline))
        omit[exposure] = dict(sources=len(retained),
                              deltas=dict(zip(LABELS,metrics([metrics(group) for group in retained.values()]),strict=True))
                              if retained else None)
    return dict(occurrences=len(pooled),sources=len(sources),
                occurrenceWeighted=dict(zip(LABELS,metrics(pooled),strict=True)),
                sourceWeighted=dict(zip(LABELS,metrics(sources),strict=True)),
                sourceResamplingRanges={name:[percentile(values,p) for p in (.025,.975)]
                                        for name,values in zip(LABELS,columns,strict=True)},
                omitOneTargetExposure=omit)


def analyze(report):
    cells, strata = [], {"PASS":[], "ABSTAIN_EVALUATED":[]}
    for cell in report["comparisons"]:
        decision = cell["trainingCheck"]["outcome"]
        assert decision == "PASS" or decision.startswith("ABSTAIN_")
        selected = [row for row in cell["rows"] if "distances" in row]
        if cell["state"] == "EVALUATED":
            assert len(selected) == cell["paired"]
        else:
            assert not selected
        cells.append(dict(exposure=cell["exposure"], referenceChip=cell["anchorChip"],
                          chip=cell["chip"], verdict=decision, evaluation=cell["state"],
                          commonPairs=cell["paired"], measured=len(selected)))
        seen = set()
        for row in selected:
            data = row["distances"]
            assert set(data) == set(METHODS) and row["sourceId"] not in seen
            assert all(len(values)==2 and all(math.isfinite(value) and value>=0 for value in values)
                       for values in data.values())
            seen.add(row["sourceId"])
            section = "PASS" if decision == "PASS" else "ABSTAIN_EVALUATED"
            strata[section].append((cell["exposure"],row["sourceId"],data))
    return dict(cells=cells,strata={key:{f"fixed7_minus_{method}":compare(rows,method)
                                       for method in ("fixed5","peak3")} for key,rows in strata.items()})


def main():
    spec = read(ROOT/"protocollo.json","e56a7623c066ad4ad0af489f5ca6e3fb4d43ff2bea39c95965a3e3e870474056")
    result = {}
    for key, (path, pin) in spec["inputs"].items():
        archived = ROOT/"sources"/(key+".json")
        result[key] = analyze(read(archived if archived.is_file() else path, pin))
    payload = dict(schema="BKL046_WFC3_PAIRED_CENTROID_SOURCE_SENSITIVITY_V1", campaigns=result,
                   independentVisitUncertaintyMeasured=False, nativeExecutions=0, scientificClosures=0)
    raw=(json.dumps(payload,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    with Path(sys.argv[1]).open("xb") as stream:
        stream.write(raw)
    print(sha256(raw).hexdigest())


if __name__=="__main__":
    main()
