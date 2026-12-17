"""Select extra IGAPS double views with confidence and geometry only."""
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path
import sys


def read(path, expected):
    raw = path.read_bytes()
    assert sha256(raw).hexdigest() == expected, path
    return raw


def context(volume, deps, plan):
    source = volume / "BKL046-IC1805-IGAPS-v1"
    program = source / "verifica-confidenza.py"
    text = read(program, plan["confidenceProgram"]).decode()
    text, marker, _ = text.partition("    if not pairs:")
    assert marker
    for file, pin in plan["inputs"].items():
        read(source / file, pin)
    check = '    freeze(base / "protocollo.json", protocol)'
    assert text.count(check) == 1
    text = text.replace(check, '    assert protocol == json.loads((base / "protocollo.json").read_bytes())')
    locate = "                confidence[valid] = confidence_by_chip[ccd][px[:, 1], px[:, 0]]"
    assert text.count(locate) == 1
    text = text.replace(locate, """                indices = np.flatnonzero(valid)
                inside = (px >= 5).all(axis=1) & (px < np.asarray(shape)-5).all(axis=1)
                for i,j in ((i,j) for i in range(-5,6) for j in range(-5,6)):
                    boxes = confidence_by_chip[ccd][px[inside,1]+i,px[inside,0]+j]
                    current = confidence[indices[inside]]
                    confidence[indices[inside]] = boxes if (i,j)==(-5,-5) else np.minimum(current, boxes)""")
    argv = sys.argv
    try:
        cap = volume / "BKL046-IC1805-fondo-posizione-v1" / "ingressi/capture/HeartNebula.zip"
        sys.argv = [str(program),str(deps),str(source),
                    str(volume / "BKL046-IC1805-fondo-riferimento-v1/protocollo.json"),
                    str(volume / "BKL046-IC1805-Gaia-v1/riscontro.json"),str(cap)]
        scope = {"__name__": "verified_helper"}
        exec(compile(text + "    return locals()\n", str(program), "exec"), scope)
        return scope["main"](), scope["np"]
    finally:
        sys.argv = argv


def select(np, rows, base, x, y, minimum, limit):
    required = (x < 2, x >= 14, y < 2, y >= 10)
    current = base.copy()
    selected = []
    used = set()
    for _ in range(limit):
        def priority(row):
            mask = row["mask"]
            union = current | mask
            added = int((mask & ~current).sum())
            deficit = sum(max(0, minimum - int((current & edge).sum()))
                          - max(0, minimum - int((union & edge).sum())) for edge in required)
            return deficit, int((mask & ~current & required[0]).sum()), added, int(mask.sum())

        eligible = [row for row in rows if used.isdisjoint(row["runs"]) and (row["mask"] & ~current).any()]
        if not eligible:
            break
        chosen = max(eligible, key=priority)
        selected.append(chosen)
        current |= chosen["mask"]
        used.update(chosen["runs"])
    return selected


def main():
    root, volume, deps, output = map(Path, sys.argv[1:])
    pp = root / "protocollo.json"
    p = json.loads(pp.read_bytes())
    ctx, np = context(volume, deps, p)
    old = json.loads(read(volume / "BKL046-IC1805-maschera-IGAPS-v1/riepilogo.json", p["previousReport"]))
    grid = ctx["grid"]
    x, y = grid.T
    base = np.zeros(len(grid), dtype=bool)
    for exposure in old["exposures"].values():
        for row in exposure["modes"]["halpha"]["samplesByCell"]:
            base[row["x"] + 16 * row["y"]] = True
    assert int(base.sum()) == old["cellsWithPairedCoverage"] == 55
    settings = p["settings"]
    candidates = []
    for (key_a, a), (key_b, b) in combinations(sorted(ctx["pairs"].items()), 2):
        if key_a[0] == key_b[0] or set(key_a[1:]) & set(key_b[1:]):
            continue
        both = np.minimum(a, b).reshape(len(grid), -1) >= settings["confidenceMinimum"]
        counts = both.sum(axis=1)
        mask = counts >= settings["minimumSites"]
        if not mask.any():
            continue
        candidates.append(dict(views=(key_a,key_b), runs=key_a[1:]+key_b[1:], mask=mask, counts=counts))
    selected = select(np,candidates,base,x,y,settings["minimumPerEdge"],settings["maxPairs"])
    result = {}
    current = base.copy()
    for i, pair in enumerate(selected, 1):
        mask = pair["mask"]
        new = mask & ~current
        current |= mask
        result[str(i)] = dict(views=pair["views"], cells=int(mask.sum()), added=int(new.sum()),
                              addedLeft=int((new & (x<2)).sum()),
                              cellsByCoordinate=[[int(v) for v in xy] for xy in grid[mask]])
    totals = dict(total=int(current.sum()), left=int((current&(x<2)).sum()), right=int((current&(x>=14)).sum()),
                  top=int((current&(y<2)).sum()), bottom=int((current&(y>=10)).sum()))
    report = dict(schema=p["schema"],protocolSha256=sha256(pp.read_bytes()).hexdigest(),
                  nonemptyPairs=len(candidates), selected=result, upperBoundWithExisting=totals,
                  candidateUniverseLeft=int(np.logical_or.reduce([a["mask"] for a in candidates])[x<2].sum()),
                  intensitiesRead=False, nativeExecutions=0, scientificClosures=0)
    raw = (json.dumps(report, sort_keys=True, indent=2, allow_nan=False)+"\n").encode()
    with output.open("xb") as stream:
        stream.write(raw)
    print(json.dumps({k:v for k,v in report.items() if k!="selected"}))
    print(json.dumps({k:{n:d for n,d in v.items() if n!="cellsByCoordinate"} for k,v in result.items()}))


if __name__ == "__main__":
    main()
