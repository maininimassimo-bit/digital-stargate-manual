"""Transfer the two archived affine maps through matched direct and debayer photometry."""
from contextlib import redirect_stdout
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
import sys

DRIVER = "b189d01f7502656a54b179d760d0d66d8c47f2f0835bf796d32d892db7602aa6"
PRIOR = "055c428c6f6828679ff924b1dd8b6cc91757399f1d302a99004676796b1040ac"
SITE = '    output={key:experiment(archive,manifest,[m[key] for m in maps]) for key in ids}'
LABELS = ("mosaic", "binnedFixedCenter", "binnedRecentered")


def pinned(path, digest):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError(f"Pin mismatch: {path.name}")
    return raw


def aggregate(ops, star, archive, manifest, entries):
    np = ops["np"]
    maps = {name: [np.linalg.inv(np.asarray(row["referenceToFrameAffine"][name])) for row in entries]
            for name in ("binned", "mosaic")}
    centers = {name: np.median([(m @ [*row["centerXY"], 1])[:2]
                               for m, row in zip(matrices, entries, strict=True)], axis=0)
               for name, matrices in maps.items()}
    center_by_mode = dict(zip(LABELS, (centers["mosaic"], centers["mosaic"], centers["binned"]), strict=True))
    sums = {}
    for i, entry in enumerate(entries):
        taps = {}
        for label in LABELS:
            matrix = maps["mosaic" if label == "mosaic" else "binned"][i]
            xsize = ops["SIZE"]
            c = matrix @ np.stack([ops["X"].ravel(), ops["Y"].ravel(), np.ones(xsize**2)])
            x, y = c[:2].reshape(2, xsize, xsize) - center_by_mode[label][:, None, None]
            taps[label] = ops["geometry"](x, y)
        for cal in "AB":
            data, valid = ops["read_stamp"](archive, entry, manifest["files"], cal)
            for channel in ops["CHANNELS"]:
                for mode in ops["MODES"]:
                    active, mask = ops["sampled_native"](data[None], valid, channel, mode)
                    for label in LABELS:
                        key = cal, channel, mode, label, entry["half"]
                        result = ops["deposit"](active, mask, taps[label])
                        if key in sums:
                            sums[key] += result
                        else:
                            sums[key] = result.copy()
    results = {}
    for cal in "AB":
        for ch in ops["CHANNELS"]:
            packed = {(mode, label, half): sums[cal, ch, mode, label, half]
                      for mode in ops["MODES"] for label in LABELS for half in (0, 1)}
            common = np.logical_and.reduce([stack[0] > 1e-8 for stack in packed.values()])
            flux = {label: {} for label in LABELS}
            state = "MEASURED"
            for (mode, label, half), val in packed.items():
                measured = ops["measure"](np.divide(val[1:], val[:1], out=np.zeros_like(val[1:]),
                                                    where=val[:1] > 1e-8), common)
                if measured is None:
                    state = "INSUFFICIENT_SHARED_APERTURE"
                    break
                flux[label].setdefault(mode, []).append(float(measured[0]))
            if state == "MEASURED" and any(min(v) <= 0 for modes in flux.values() for v in modes.values()):
                state = "NONPOSITIVE_FLUX"
            results.setdefault(cal, {})[ch] = dict(state=state, commonPixels=int(common.sum()),
                                                    flux=flux if state == "MEASURED" else {})
    return dict(star=star, shiftBinnedCenterPx=float(np.linalg.norm(centers["binned"]-centers["mosaic"])),
                results=results)


def main(driver, mosaic):
    path = driver / "debayer-reale.py"
    source = pinned(path, DRIVER).decode()
    before = json.loads(pinned(driver / "riscontro.json", PRIOR))
    if source.count(SITE) != 1:
        raise ValueError("Unexpected original archive loop")
    output = []
    addition = "    extra(globals(), archive, manifest, maps, ids)\n"

    def record(ops, archive, manifest, maps, ids):
        for star in ids:
            output.append(aggregate(ops, star, archive, manifest, [m[star] for m in maps]))

    context = {"__name__": "instrumented", "extra": record}
    previous_argv = sys.argv
    try:
        sys.argv = [str(path), str(mosaic)]
        capture = StringIO()
        with redirect_stdout(capture):
            exec(compile(source.replace(SITE, addition + SITE), str(path), "exec"), context)
    finally:
        sys.argv = previous_argv
    if json.loads(capture.getvalue()) != before or len(output) != 53:
        raise ValueError("Full mosaic baseline changed")
    np = context["np"]
    summaries = []
    for cal in "AB":
        for channel in context["CHANNELS"]:
            cells = [r["results"][cal][channel] for r in output]
            selected = [c["flux"] for c in cells if c["state"] == "MEASURED"]
            metrics = {}
            if selected:
                for label in LABELS:
                    endpoints = {}
                    for mode in context["MODES"]:
                        nominal = np.array([row["mosaic"][mode] for row in selected])
                        current = np.array([row[label][mode] for row in selected])
                        repeats = 200*abs(current[:, 0]-current[:, 1])/current.sum(axis=1)
                        change = 100*abs(current.sum(axis=1)/nominal.sum(axis=1)-1)
                        endpoints[mode] = dict(repeatabilityP90Pct=float(np.quantile(repeats, .90)),
                                               fluxChangeFromMosaicP90Pct=float(np.quantile(change, .90)))
                    metrics[label] = endpoints
            counts = {key: sum(c["state"] == key for c in cells)
                      for key in ("MEASURED", "INSUFFICIENT_SHARED_APERTURE", "NONPOSITIVE_FLUX")}
            summaries.append(dict(calibration=cal, channel=channel, statuses=counts, outcomes=metrics))
    return dict(schema="BKL046_REAL_M8M20_AFFINE_DEBAYER_PHOTOMETRIC_TRANSFER_V1", baselineReproduced=True,
                frames=14, rows=output, summaries=summaries, nativeExecutions=0, scientificClosures=0)


if __name__ == "__main__":
    print(json.dumps(main(*(Path(k) for k in sys.argv[1:])), indent=2, sort_keys=True, allow_nan=False))
