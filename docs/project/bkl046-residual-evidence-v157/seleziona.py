"""Find exactly the maximal new left-edge coverage under no reuse of older exposures."""
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path
import sys


def read(path, expected):
    raw = path.read_bytes()
    assert sha256(raw).hexdigest() == expected, path
    return raw


def solve(candidates, limit):
    """Enumerate disjoint candidates with strictly new left bits."""
    best = (0, 0, ())
    visited = 0

    def search(index, chosen, runs, left, all_cells):
        nonlocal best, visited
        visited += 1
        # Use at most the fewest pairs when the two coverage counts tie.
        if (left.bit_count(), all_cells.bit_count(), -len(chosen)) > (
                best[0], best[1], -len(best[2])):
            best = (left.bit_count(), all_cells.bit_count(), chosen)
        if len(chosen) == limit:
            return
        for pos in range(index, len(candidates)):
            c = candidates[pos]
            if runs.isdisjoint(c["runs"]) and (c["left"] & ~left):
                search(pos + 1, (*chosen,pos), runs|c["runs"], left|c["left"], all_cells|c["cells"])

    search(0, (), set(), 0, 0)
    return best, visited


def codeword(indices):
    result = 0
    for i in indices:
        result |= 1 << int(i)
    return result


def fixtures():
    example = [
        dict(runs={1,2}, left=0b0011, cells=0b0011),
        dict(runs={1,3}, left=0b1100, cells=0b1100),
        dict(runs={4,5}, left=0b0101, cells=0b0101),
        dict(runs={6,7}, left=0b0010, cells=0b0010),
    ]
    best, _ = solve(example, 2)
    assert best == (3,3,(0,2))
    best2, _ = solve(example, 3)
    assert best2 == (4,4,(1,2,3))
    return True


def main():
    root, volume, deps, output = map(Path, sys.argv[1:])
    p_path = root/"protocollo.json"
    p = json.loads(p_path.read_bytes())
    previous = volume/"BKL046-IC1805-IGAPS-bordi-coppie-v1"
    scope = {"__name__":"frozen_confidence"}
    helper = previous/"seleziona.py"
    exec(compile(read(helper,p["v156Code"]),str(helper),"exec"),scope)
    earlier = json.loads(read(previous/"protocollo.json",p["v156Protocol"]))
    ctx,np = scope["context"](volume,deps,earlier)
    selection = json.loads(read(previous/"selezione.json",p["v156Selection"]))
    original = json.loads(read(previous/"riepilogo.json",p["v156Result"]))
    old = json.loads(read(volume/"BKL046-IC1805-maschera-IGAPS-v1/riepilogo.json",earlier["previousReport"]))
    base = np.zeros(192,dtype=bool)
    def add(rows):
        for r in rows:
            base[r["x"]+16*r["y"]] = True
    for ex in old["exposures"].values():
        add(ex["modes"]["halpha"]["samplesByCell"])
    for pair in original["traces"].values():
        add(pair["cellsByCoordinate"])
    assert int(base.sum()) == 89
    grid = ctx["grid"]
    x,y = grid.T
    left = x<2
    assert int((base&left).sum()) == 9
    old_fields = {field for key,value in old["exposures"].items() for field in (key,value["partner"])}
    used = {run for record in selection["selected"].values() for view in record["views"] for run in view[1:]}
    used |= {run for key in ctx["pairs"] if key[0] in old_fields for run in key[1:]}
    records = []
    overlapping = []
    free_union = 0
    any_union = 0
    for (a, ca), (b, cb) in combinations(sorted(ctx["pairs"].items()),2):
        runs = set(a[1:]+b[1:])
        if a[0]==b[0] or len(runs)!=4:
            continue
        valid = np.minimum(ca,cb).reshape(192,-1) >= earlier["settings"]["confidenceMinimum"]
        cells = valid.sum(axis=1) >= earlier["settings"]["minimumSites"]
        gains = cells & ~base
        new_left = codeword(np.flatnonzero(gains & left))
        if not new_left:
            continue
        any_union |= new_left
        overlapping.append(dict(views=[a,b],runs=runs,left=new_left,mask=cells))
        if runs & used:
            continue
        free_union |= new_left
        records.append(dict(views=[a,b],runs=runs,left=new_left,cells=codeword(np.flatnonzero(gains)),
                            mask=cells))
    best, visited = solve(records,p["maxAdditionalPairs"])
    chosen = {}
    combined = base.copy()
    for i,index in enumerate(best[2],1):
        record = records[index]
        mask = record["mask"]
        chosen[str(i)] = dict(views=record["views"],cells=int(mask.sum()),
            addedLeft=int((mask & ~combined & left).sum()),
            cellsByCoordinate=grid[mask].tolist())
        combined |= mask
    assert int((combined&left).sum()) == 9 + best[0]
    best_geometry = (0, 0, 0)
    best_choice = ()
    for count in range(1,min(p["maxAdditionalPairs"],len(overlapping))+1):
        for group in combinations(overlapping,count):
            potential = 0
            run_set = set()
            for row in group:
                potential |= row["left"]
                run_set |= row["runs"]
            ranking = (potential.bit_count(),-len(run_set-used),-count)
            if ranking > best_geometry:
                best_geometry,best_choice=ranking,group
    shared = {}
    joined = base.copy()
    for i,row in enumerate(best_choice,1):
        mask = row["mask"]
        shared[str(i)] = dict(views=row["views"],cells=int(mask.sum()),addedLeft=int((mask&~joined&left).sum()),
                             cellsByCoordinate=grid[mask].tolist())
        joined |= mask
    total = int(combined.sum())
    expected = dict(total=total,left=int((combined&left).sum()),
                    right=int((combined&(x>=14)).sum()),top=int((combined&(y<2)).sum()),
                    bottom=int((combined&(y>=10)).sum()))
    report = dict(schema=p["schema"], protocolSha256=sha256(p_path.read_bytes()).hexdigest(),
                  alreadyUsedRuns=len(used), candidatesWithNewLeft=len(records),
                  maxLeftWithAnySelectedPair=9+any_union.bit_count(),
                  upperBoundLeftWithoutOldRuns=9+free_union.bit_count(),
                  optimalAdditionalLeftWithinQuota=best[0],
                  upperBoundWithExisting=expected,
                  combinationsEvaluated=visited, strictSelection=chosen, selected=shared,
                  leftWithSharedRuns=int((joined&left).sum()), additionalUniqueRunsWithSharing=-best_geometry[1],
                  intensitiesRead=False,
                  fixturePassed=fixtures(), nativeExecutions=0, scientificClosures=0)
    raw = (json.dumps(report,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    with output.open("xb") as stream:
        stream.write(raw)
    print(json.dumps({k:v for k,v in report.items() if k!="selected"}))
    print(json.dumps({k:{a:b for a,b in v.items() if a!="cellsByCoordinate"} for k,v in chosen.items()}))


if __name__=="__main__":
    main()
