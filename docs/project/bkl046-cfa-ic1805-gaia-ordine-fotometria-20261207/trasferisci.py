"""Photometric transfer of the frozen Gaia adjustments on real IC 1805 mosaics."""
from contextlib import redirect_stdout
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
import runpy
import sys
from tempfile import TemporaryDirectory

DRIVER = "c6d978bb1188c67cab5b251b1282ffd379a07181111e240129b1e8af789e01c9"
PRIOR = "92aa576b08abaedc83bd78f325078e2e40591cc6ec075b3add28c12f09558eb4"
CORRECTIONS = "be9dd62d1e3459de95750141ec7ab47f10a7105da7f7caba228f9264c2a6b342"
VECTORS = "be03d95e8577283c2f09495ec56f5ee86576a6daa08eab5226e00c757f389cfd"
SITE = "    origin = state[\"starts\"][q]"
CONSUME = "    collect(globals(), state, key, q, half, a, b, valid, origin, center)\n"
SITE2 = "    x, y = X + center[0], Y + center[1]"
LABELS = ("nominal", "sourceHistory", "otherCells")


def pinned(path, expected):
    value = path.read_bytes()
    if sha256(value).hexdigest() != expected:
        raise ValueError(f"Pin mismatch: {path.name}")
    return value


def run(root, packages, dll, work):
    base = root / "BKL046-CFA-IC1805-Debayer-Ordine-Reale-20261207"
    correction_code = root / "BKL046-CFA-IC1805-Gaia-trasferimento-kernel-20261203" / "verifica.py"
    prior = pinned(base / "riscontro.json", PRIOR)
    path = base / "debayer-ic1805.py"
    source = pinned(path, DRIVER).decode()
    if source.count(SITE) != 1 or source.count(SITE2) != 1:
        raise ValueError("Unexpected calibration instrumentation site")
    pinned(correction_code, CORRECTIONS)
    select = runpy.run_path(str(correction_code))["select_groups"]
    vector_file = root / "BKL046-CFA-IC1805-Gaia-predicibilita-20261203" / "vettori.json"
    vectors = json.loads(pinned(vector_file, VECTORS))
    if len(vectors) != 1123:
        raise ValueError("Unexpected Gaia cohort")
    totals, counts = {}, {}
    proposals = None

    def collect(ops, state, key, q, half, a, b, valid, origin, center):
        nonlocal proposals
        if proposals is None:
            proposals = select(state["per_frame"], state["catalog"]["inputs"]["lights"][1:],
                               state["ids"], vectors, state["stellar"]["referenceTiles"])
            if len(proposals) != 319:
                raise ValueError("Unexpected linked correction opportunities")
        if q not in proposals:
            return
        np = ops["np"]
        counts.setdefault(key, [0, 0])[half] += 1
        for label, (dx, dy) in zip(LABELS, ((0., 0.), *proposals[q]), strict=True):
            taps = ops["geometry"](ops["X"] + center[0] - dx, ops["Y"] + center[1] - dy)
            for calibration, data in zip("AB", (a, b), strict=True):
                for channel in ops["CHANNELS"]:
                    for mode in ops["MODES"]:
                        cell = (key, calibration, channel, label, half, mode)
                        values, mask = ops["sampled_native"](data[None], valid, channel, mode)
                        result = ops["deposit"](values, mask, taps)
                        if cell in totals:
                            totals[cell] += result
                        else:
                            totals[cell] = result.copy()

    ops = {"__name__": "instrumented", "collect": collect}
    saved = sys.argv
    try:
        with TemporaryDirectory(prefix="debayer-", dir=work) as temporary:
            output = Path(temporary) / "baseline.json"
            sys.argv = [str(path), str(output), str(root), str(packages), str(dll)]
            with redirect_stdout(StringIO()):
                exec(compile(source.replace(SITE2, CONSUME + SITE2), str(path), "exec"), ops)
            if output.read_bytes() != prior:
                raise ValueError("Native geometry baseline replay changed")
    finally:
        sys.argv = saved

    np = ops["np"]
    rows = []
    for key in sorted(ops["counts"]):
        halves = counts.get(key, [0, 0])
        entry = dict(ordinal=key, posesByHalf=halves, results={})
        for cal in "AB":
            by_channel = {}
            for channel in ops["CHANNELS"]:
                if not min(halves):
                    by_channel[channel] = {"state": "MISSING_CORRECTED_HALF"}
                    continue
                packed = {(label, half, mode): totals[key, cal, channel, label, half, mode]
                          for label in LABELS for half in (0, 1) for mode in ops["MODES"]}
                common = np.logical_and.reduce([stack[0] > 1e-8 for stack in packed.values()])
                values = {}
                for (label, half, mode), stack in packed.items():
                    normalized = np.divide(stack[1:], stack[:1], out=np.zeros_like(stack[1:]),
                                           where=stack[:1] > 1e-8)
                    measured = ops["measure"](normalized, common)
                    if measured is None:
                        break
                    values.setdefault(label, {}).setdefault(mode, []).append(float(measured[0]))
                if len(values) != len(LABELS) or any(len(v) != 2 for modes in values.values() for v in modes.values()):
                    by_channel[channel] = {"state": "INSUFFICIENT_SHARED_APERTURE"}
                    continue
                state = "MEASURED" if all(min(v)>0 for modes in values.values() for v in modes.values()) else "NONPOSITIVE_FLUX"
                by_channel[channel] = dict(state=state, commonPixels=int(common.sum()), flux=values)
            entry["results"][cal] = by_channel
        rows.append(entry)
    summaries = []
    for cal in "AB":
        for channel in ops["CHANNELS"]:
            selected = [r["results"][cal][channel]["flux"] for r in rows
                        if r["results"][cal][channel]["state"] == "MEASURED"]
            counts_by_state = {k: sum(r["results"][cal][channel]["state"] == k for r in rows)
                               for k in ("MEASURED", "MISSING_CORRECTED_HALF", "INSUFFICIENT_SHARED_APERTURE", "NONPOSITIVE_FLUX")}
            metrics = {}
            if selected:
                for label in LABELS:
                    endpoints = {}
                    for mode in ops["MODES"]:
                        nominal = np.array([r["nominal"][mode] for r in selected])
                        current = np.array([r[label][mode] for r in selected])
                        repeatability = 200*abs(current[:, 0]-current[:, 1])/current.sum(axis=1)
                        change = 100*abs(current.sum(axis=1)/nominal.sum(axis=1)-1)
                        endpoints[mode] = dict(repeatabilityP90Pct=float(np.quantile(repeatability, .90)),
                                               fluxChangeFromNominalP90Pct=float(np.quantile(change, .90)))
                    metrics[label] = endpoints
            summaries.append(dict(calibration=cal, channel=channel, statuses=counts_by_state, outcomes=metrics))
    return dict(schema="BKL046_REAL_IC1805_GAIA_DEBAYER_PHOTOMETRIC_TRANSFER_V1", baselineExactReplay=True,
                eligibleSourceAssociations=len(proposals), retainedAssociations=sum(sum(v) for v in counts.values()),
                rows=rows, summaries=summaries, nativeExecutions=0, scientificClosures=0)


if __name__ == "__main__":
    result = run(*(Path(k) for k in sys.argv[1:]))
    print(json.dumps(result, indent=2, sort_keys=True, allow_nan=False))
