"""Locate broad-band colour changes across five equal-response F673N segments."""
from hashlib import sha256
import json
from pathlib import Path
import sys

SETUP_PIN = "f4632c170baeeaa8630a9fd9801db3583e216b9b11582fe5d8cda6ab01694054"
DECOMP_PIN = "c60a56cad256655bc33027e55b165975bcbaf4cf2db40ba11243c084bf54ebda"
RED = "F673N"
MIDDLE = "F656N"


def checked(path, expected):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != expected:
        raise ValueError(f"Pin differs: {path.name}")
    return raw


def freeze_bins(tw, tr, integrate, np):
    midpoint = (tw[1:] + tw[:-1])/2
    increments = integrate(tw, tw*tr, midpoint*np.interp(midpoint, tw, tr))
    cdf = np.r_[0, np.cumsum(increments)]
    if not np.all(np.diff(cdf) >= 0) or cdf[-1] <= 0:
        raise ValueError("Invalid passband measure")
    edges = [float(tw[0])]
    for fraction in (0.2, 0.4, 0.6, 0.8):
        goal = fraction*cdf[-1]
        i = int(np.searchsorted(cdf, goal) - 1)
        if increments[i] <= 0:
            raise ValueError("Zero response at boundary")
        left, right = float(tw[i]), float(tw[i+1])
        for _ in range(48):
            middle = (left+right)/2
            mid = (float(tw[i])+middle)/2
            part = (middle-tw[i])*(tw[i]*tr[i] + 4*mid*np.interp(mid, tw, tr)
                                   + middle*np.interp(middle, tw, tr))/6
            if cdf[i]+part < goal:
                left = middle
            else:
                right = middle
        edges.append((left+right)/2)
    return np.array([*edges, float(tw[-1])])


def split(air, flux_air, tw, tr, edges, ops, np):
    wave, jac = ops["vacuum"](air)
    flux = flux_air/jac
    inside = wave[(wave >= tw[0]) & (wave <= tw[-1])]
    grid = np.unique(np.concatenate((tw, edges, inside)))
    mid = (grid[1:]+grid[:-1])/2
    weight = grid*np.interp(grid, tw, tr)
    weight_mid = mid*np.interp(mid, tw, tr)
    sky = np.interp(grid, wave, flux, left=np.nan, right=np.nan)
    sky_mid = np.interp(mid, wave, flux, left=np.nan, right=np.nan)
    valid = np.isfinite(sky[1:]) & np.isfinite(sky[:-1]) & np.isfinite(sky_mid)
    groups = np.searchsorted(edges[1:-1], mid)
    response = ops["integrate"](grid, weight, weight_mid)
    weighted = ops["integrate"](grid, weight*sky, weight_mid*sky_mid)
    result, coverage = [], []
    for i in range(len(edges)-1):
        segment = groups == i
        selected = segment & valid
        result.append(float(weighted[selected].sum()))
        coverage.append(float(response[selected].sum()/response[segment].sum()))
    if min(result) <= 0 or min(coverage) < .99:
        raise ValueError("Segment lacks flux support")
    return result, coverage


def main():
    archive, runtime, support, out = map(Path, sys.argv[1:])
    work = archive/"BKL046-NGC1850-MUSE-finestre-coppia-20261203"
    original = work/"verifica.py"
    source = checked(original, SETUP_PIN).decode()
    setup, boundary, _ = source.partition("replay_drift =")
    if not boundary:
        raise ValueError("Missing extraction boundary")
    sys.argv = [str(original), str(archive), str(work), str(runtime), str(support)]
    ctx = {"__name__": "pinned_setup", "__file__": str(original)}
    exec(compile(setup, str(original), "exec"), ctx)
    np, base, bands = ctx["np"], ctx["base"], ctx["bands"]
    edges = freeze_bins(*bands[RED], base["integrate"], np)
    decomposition = json.loads(checked(
        archive/"BKL046-NGC1850-MUSE-scomposizione-bande-20261204"/"riscontro.json", DECOMP_PIN))
    counts = {}
    worst = 0.
    for folder, cut in ctx["scopes"]:
        pid, sid = cut["product"], cut["sourceId"]
        target = folder/cut["name"]
        expected = ctx["expected"][pid][sid]
        rows = []

        def pinned(path, source_id):
            if path != target or source_id != sid:
                raise ValueError("Unexpected spectrum")
            raw = checked(path, cut["sha256"])
            if len(raw) != cut["bytes"]:
                raise ValueError("Unexpected cutout size")
            return raw

        def synthetic(air, flux, wave, throughput):
            band = ctx["curve_names"][id(wave)]
            n, cover = base["synthetic"](air, flux, wave, throughput)
            result = None
            if band == RED:
                result, coverage = split(air, flux, wave, throughput, edges, base, np)
                # The inserted segment edges are internal to the frozen band.
                np.testing.assert_allclose(sum(result), n, rtol=2e-6, atol=0)
            rows.append((band, n, result))
            return n, cover

        trials = ctx["model"]["extract"]({**base, "pinned": pinned, "synthetic": synthetic},
                                         target, sid, ctx["centers"][pid][sid], bands)
        for i, (name, trial) in enumerate(trials.items()):
            if not trial["eligible"] or not expected[name]["eligible"]:
                raise ValueError("Original model eligibility changed")
            rr = rows[i*len(bands):(i+1)*len(bands)]
            values = {}
            for band, total, pieces in rr:
                ref = expected[name]["filters"][band]["counts"]
                worst = max(worst, abs(total/ref-1))
                np.testing.assert_allclose(total, ref, rtol=1e-6, atol=0)
                values[band] = dict(total=total, pieces=pieces)
            counts.setdefault(pid, {}).setdefault(sid, {})[name] = values
    reference = decomposition["reference"]
    target, neighbour = decomposition["targets"]
    results = []
    for visit in decomposition["records"]:
        pid = visit["product"]
        for trial in visit["models"]:
            key = trial["model"]

            def ratio(product, omit=None, alone=None):
                bins = counts[product]
                def colour(star):
                    pair = bins[star][key]
                    red = pair[RED]["total"]
                    if omit is not None:
                        red -= pair[RED]["pieces"][omit]
                    if alone is not None:
                        red = pair[RED]["pieces"][alone]
                    return red/pair[MIDDLE]["total"]
                return colour(target)/colour(neighbour)

            original = np.log(ratio(pid)/ratio(reference))
            np.testing.assert_allclose(original, trial["full"]["logTerms"]["redMinusF656N"], rtol=0, atol=1e-6)
            leave_out = [float(np.log(ratio(pid, omit=i)/ratio(reference, omit=i))) for i in range(5)]
            single = [float(np.log(ratio(pid, alone=i)/ratio(reference, alone=i))) for i in range(5)]
            results.append(dict(product=pid, utc=visit["midUtc"], model=key, fullLog=float(original),
                                omitSegmentLog=leave_out, oneSegmentLog=single))
    if len(results) != 15:
        raise ValueError("Unexpected model comparisons")
    record = dict(schema="BKL046_NGC1850_F673N_SEGMENTS_V1", setupSha256=SETUP_PIN,
        decompositionSha256=DECOMP_PIN, segmentEdgesVacuumAngstrom=edges.tolist(),
        maxRelativeReplayDrift=worst, comparisons=results,
        negativeFull=sum(r["fullLog"] < 0 for r in results),
        negativeAfterRemovingOne=[sum(r["omitSegmentLog"][i] < 0 for r in results) for i in range(5)],
        negativeSegmentAlone=[sum(r["oneSegmentLog"][i] < 0 for r in results) for i in range(5)],
        scientificClosures=0, nativePixInsightRuns=0)
    with out.open("x", encoding="utf-8", newline="\n") as f:
        print(json.dumps(record, sort_keys=True, indent=2, allow_nan=False), file=f)
    print(json.dumps({k:v for k,v in record.items() if k != "comparisons"}))


if __name__ == "__main__":
    main()
