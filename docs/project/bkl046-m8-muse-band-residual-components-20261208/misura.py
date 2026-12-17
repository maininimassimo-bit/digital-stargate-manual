"""Decompose M8 common-sky NB659 disagreement without fitting either pointing."""
import ast
from hashlib import sha256
import json
from math import fsum, isclose, sqrt
from pathlib import Path
from statistics import median
import sys

POLICY_PIN = "0d1275b1aabb72f38e7c9e07dbb44ac1201fd35ca50d24d61154ac742b64333d"


def read(path, pin):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != pin:
        raise ValueError(f"SOURCE_PIN: {path.name}")
    return raw


def metric_order(producer):
    syntax = ast.parse(producer)
    names = [ast.literal_eval(node.value) for node in syntax.body
             if isinstance(node, ast.Assign) and any(
                 isinstance(item, ast.Name) and item.id == "METRICS" for item in node.targets)]
    if len(names) != 1 or len(names[0]) != len(set(names[0])):
        raise ValueError("METRIC_ORDER")
    return names[0]


def describe(values):
    count = len(values)
    if not count:
        return {"rows": 0, "metrics": None}
    band = [row[0] for row in values]
    lines = [row[1] for row in values]
    other = [a-b for a, b in values]
    total_power = fsum(x*x for x in band)
    line_power = fsum(x*x for x in lines)
    other_power = fsum(x*x for x in other)
    cross = 2*fsum(a*b for a, b in zip(lines, other, strict=True))
    assert isclose(total_power, fsum((line_power, other_power, cross)), rel_tol=1e-12, abs_tol=1e-12)
    shares = [abs(a)/(abs(a)+abs(b)) for a, b in zip(lines, other, strict=True) if abs(a)+abs(b) > 0]
    metrics = dict(bandRms=sqrt(total_power/count), linesRms=sqrt(line_power/count),
                   remainderRms=sqrt(other_power/count), bandSSE=total_power, linesSSE=line_power,
                   remainderSSE=other_power, twiceCrossSum=cross,
                   linePowerOverBand=line_power/total_power if total_power else None,
                   remainderPowerOverBand=other_power/total_power if total_power else None,
                   crossPowerOverBand=cross/total_power if total_power else None,
                   medianAbsoluteLineFraction=median(shares) if shares else None,
                   rowsLinesDominate=sum(a > .5 for a in shares), undefinedLineFractions=count-len(shares),
                   rowsCancellation=sum(a*b < 0 for a,b in zip(lines,other,strict=True)))
    return dict(rows=count, metrics=metrics)


def demean(values):
    n = len(values)
    if not n:
        return []
    means = [fsum(col)/n for col in zip(*values, strict=True)]
    return [(x-means[0], y-means[1]) for x, y in values]


def adjacent(cells, direction):
    used = set()
    edges = []
    for a in sorted(cells):
        b = a[0]+direction[0], a[1]+direction[1]
        if a not in used and b in cells and b not in used:
            used.update((a,b))
            edges.append((a,b))
    return edges


def analyze(grid, policy, metrics):
    band = metrics.index(policy["bandField"])
    lines = metrics.index(policy["lineField"])
    scale = policy["scaleUnit"]
    cells = {}
    symmetric = []
    for row in grid["rows"]:
        a, b = row["left"],row["right"]
        assert len(a) == len(b) == len(metrics)
        key = tuple(row["cell"])
        assert key not in cells and len(key) == 2
        cells[key] = ((b[band]-a[band])/scale, (b[lines]-a[lines])/scale)
        den = abs(b[band])+abs(a[band])
        if den:
            symmetric.append(abs(b[band]-a[band])/den)
    if symmetric:
        assert isclose(median(symmetric),grid["summaries"][policy["bandField"]]["medianSymmetricDifference"],
                       rel_tol=1e-14)
    ordered = list(sorted(cells.items()))
    values = [value for _,value in ordered]
    supports = len(values) >= policy["minimumRows"]
    local = dict(gridPhaseArcsec=grid["phaseArcsec"], commonSkySamples=grid["commonPoints"],
                 retainedRows=len(values), insufficientBlocks=grid["insufficientBlocks"],
                 aboveDescriptiveMinimum=supports, raw=describe(values),
                 demeaned=describe(demean(values)))
    local["leaveOneOut"] = [dict(omitted=key, **describe(values[:i]+values[i+1:]))
                           for i,(key,_) in enumerate(ordered)]
    local["adjacent"] = []
    for label,direction in (("x",(1,0)),("y",(0,1))):
        edges = adjacent(cells,direction)
        differences = [(cells[b][0]-cells[a][0],cells[b][1]-cells[a][1]) for a,b in edges]
        local["adjacent"].append(dict(direction=label,cells=edges,
            aboveDescriptiveMinimum=len(edges)>=policy["minimumAdjacentPairs"], **describe(differences)))
    return local


def main(source, producer, output):
    policy = json.loads(read(Path(__file__).with_name("protocollo.json"), POLICY_PIN))
    original = json.loads(read(source, policy["sourceSha256"]))
    metrics = metric_order(read(producer, policy["producerSha256"]))
    assert len(original["pairs"]) == policy["pairCount"]
    pairs = []
    for pair in original["pairs"]:
        grids = pair["grids"]
        assert [x["phaseArcsec"] for x in grids] == policy["gridPhasesArcsec"]
        pairs.append(dict(left=pair["left"],right=pair["right"],
                          grids=[analyze(grid,policy,metrics) for grid in grids]))
    report = dict(schema="BKL046_M8_MUSE_BAND_RESIDUAL_COMPONENT_V1", pairs=pairs, protocolSha256=POLICY_PIN,
                  sourceSha256=policy["sourceSha256"], producerSha256=policy["producerSha256"],
                  observationalBlocksReused=True, independentUncertaintyCoverage=False,
                  exactPsfMatchQualified=False, absoluteCalibrationAccepted=False,
                  scientificClosures=0,nativeExecutions=0)
    with output.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(report,f,indent=2,sort_keys=True,allow_nan=False)
        f.write("\n")


if __name__ == "__main__":
    main(*(Path(x) for x in sys.argv[1:]))