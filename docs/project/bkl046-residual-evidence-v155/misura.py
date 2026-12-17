"""Test actual IGAPS auxiliary-mask coverage on the fixed IC1805 science grid."""
from hashlib import sha256
import json
from pathlib import Path
import sys


def read(path, expected):
    raw = path.read_bytes()
    assert sha256(raw).hexdigest() == expected, path
    return raw


def acquire(p, volume, deps):
    folder = volume / "BKL046-IC1805-IGAPS-campi-riservati-v1"
    source = folder / "verifica.py"
    text = read(source, p["historicalProgram"]).decode()
    context, marker, _ = text.partition("    observed_reports = []")
    assert marker
    check = '    freeze(base / "protocollo.json", protocol)'
    assert context.count(check) == 1
    context = context.replace(check, '    assert json.loads(json.dumps(protocol)) == json.loads((base / "protocollo.json").read_bytes())')
    argv = sys.argv
    try:
        cap = volume / "BKL046-IC1805-fondo-posizione-v1" / "ingressi" / "capture" / "HeartNebula.zip"
        paths = (deps, folder, volume / "BKL046-IC1805-IGAPS-continuo-v1",
                 volume / "BKL046-IC1805-IGAPS-trasferimento-v1", volume / "BKL046-IC1805-IGAPS-v1",
                 volume / "BKL046-IC1805-fondo-riferimento-v1" / "protocollo.json",
                 volume / "BKL046-IC1805-Gaia-v1" / "riscontro.json", cap,
                 volume / "BKL046-IC1805-Gaia-v1" / "gaia-esa.csv",
                 volume / "BKL046-IC1805-IGAPS-riga-v1" / "riscontro.json")
        sys.argv = [str(source), *map(str, paths)]
        namespace = {"__name__": "verified_helper"}
        exec(compile(context + "    return locals()\n", str(source), "exec"), namespace)
        return namespace["main"](), namespace["np"]
    finally:
        sys.argv = argv


def folds(grid):
    parity = grid.sum(axis=1) % 2 == 0
    return dict(parity0=parity, parity1=~parity, left=grid[:, 0] < 2, right=grid[:, 0] >= 14,
                top=grid[:, 1] < 2, bottom=grid[:, 1] >= 10)


def support(clean, grid, minimum):
    splits = {k: [int((clean & m).sum()), int((clean & ~m).sum())] for k, m in folds(grid).items()}
    return dict(cleanCells=int(clean.sum()), splitValidationTraining=splits,
                sufficient=all(min(x) >= minimum for x in splits.values()))


def rank_mask(np, cells, values, fraction, minimum):
    count = max(minimum, int(np.ceil(len(cells) * fraction)))
    # Stable geometric tie break is fixed in the protocol.
    order = np.lexsort((cells, -values))
    return set(map(int, cells[order[:count]]))


def main():
    root, volume, deps, output = map(Path, sys.argv[1:])
    pp = root / "protocollo.json"
    protocol = json.loads(pp.read_bytes())
    ctx, np = acquire(protocol, volume, deps)
    assert np.__version__ == "2.3.5"
    grid = ctx["grid"]
    frames = ctx["frames"]
    coeff = ctx["coeff"]
    assert len(grid) == 192
    historical = json.loads(read(volume / "BKL046-IC1805-IGAPS-campi-riservati-v1" / "riscontro.json",
                                 protocol["historicalReport"]))
    known = {row["field"]: row for row in historical["overlaps"]}
    footprint = np.zeros(len(grid), dtype=bool)
    some = {key: np.zeros(len(grid), dtype=bool) for key in ("halpha", "continuum")}
    unanimous = {key: np.zeros(len(grid), dtype=bool) for key in ("halpha", "continuum")}
    details = {}
    for first, second in ctx["epochs"]:
        h0, r0, h1, r1 = [frames[field, band].reshape(len(grid), -1)
                          for field, band in ((first,"halpha"),(first,"r_i"),(second,"halpha"),(second,"r_i"))]
        inputs = np.isfinite(h0) & np.isfinite(r0) & np.isfinite(h1) & np.isfinite(r1)
        counts = inputs.sum(axis=1)
        selected = counts >= protocol["minimumCommonSites"]
        cells = np.flatnonzero(selected)
        assert grid[cells].tolist() == known[first]["cells"]
        assert counts[cells].tolist() == known[first]["commonSamples"]
        assert len(cells) >= 16
        k = coeff["0834o_" + second.split("_", 1)[1]]
        footprint |= selected
        modes = {}
        for mode, left, right in (("halpha", h0, h1), ("continuum", h0-k*r0, h1-k*r1)):
            estimate = [[float(np.median(arr[c, inputs[c]])) for c in cells] for arr in (left, right)]
            a, b = [rank_mask(np, cells, np.asarray(v), protocol["upperFraction"], 1) for v in estimate]
            joined, both = a | b, a & b
            some[mode][list(joined)] = True
            unanimous[mode][list(both)] = True
            modes[mode] = dict(maskSizeEach=[len(a),len(b)], same=len(both), union=len(joined),
                               jaccard=len(both)/len(joined), samplesByCell=[
                                    dict(x=int(grid[c,0]), y=int(grid[c,1]), commonSamples=int(counts[c]),
                                         values=[estimate[0][i],estimate[1][i]], flags=[int(c) in a,int(c) in b])
                                    for i,c in enumerate(cells)])
        details[first] = dict(partner=second, commonCells=len(cells), modes=modes)
    assert set(known) == set(details)
    masks = {}
    for mode in some:
        masks[mode] = dict(possibleExcluded=int(some[mode].sum()), confirmedExcluded=int(unanimous[mode].sum()),
                           supportedClean= support(footprint & ~some[mode], grid, protocol["minCellsPerSide"]),
                           optimisticKnownSupport= support(footprint & ~unanimous[mode], grid, protocol["minCellsPerSide"]),
                           unsupportedIfOtherCellsAssumedClean=support(~some[mode], grid, protocol["minCellsPerSide"]))
    result = dict(schema=protocol["schema"], protocolSha256=sha256(pp.read_bytes()).hexdigest(),
                  totalCells=len(grid), cellsWithPairedCoverage=int(footprint.sum()),
                  unmeasuredCells=int((~footprint).sum()), exposures=details, models=masks,
                  nativeExecutions=0, scientificClosures=0)
    with output.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(result, stream, sort_keys=True, indent=2, allow_nan=False)
        stream.write("\n")


if __name__ == "__main__":
    main()
