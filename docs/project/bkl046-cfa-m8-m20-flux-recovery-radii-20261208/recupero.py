"""Recover synthetic Gaussian flux through the frozen M8–M20 masks and maps."""
from hashlib import sha256
import json
from pathlib import Path
import sys

PIN = "3c7148abe057d37bc71e724673f9d1ebd057713dceb88a1a35ee9e45b7a2eaec"


def exact(path, digest):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError(f"Pin differs: {path.name}")
    return raw


def main(baseline, physical, archive, radius_report, output):
    plan = json.loads(exact(Path(__file__).with_name("protocollo.json"), PIN))
    path = baseline / "trasferisci.py"
    source = exact(path, plan["historicalDriverSha256"]).decode()
    expected = json.loads(exact(baseline / "riscontro.json", plan["historicalReportSha256"]))
    radius = json.loads(exact(radius_report, plan["radiusReferenceSha256"]))
    cohort = {ch: set(radius["result"][ch]["starIds"]) for ch in "RGB"}
    recovered = {}
    runtime = {}

    def inject(ops, entry, model, cal, ch, mode, valid, taps, sums):
        active, mask = ops["sampled_native"](model, valid, ch, mode)
        for label, geometry in taps.items():
            key = cal, ch, mode, label, entry["half"]
            packed = ops["deposit"](active, mask, geometry)
            if key in sums:
                sums[key] += packed
            else:
                sums[key] = packed

    def model(ops, matrix, center):
        np = ops["np"]
        runtime["np"] = np
        samples = np.stack([ops["X"].ravel(), ops["Y"].ravel(), np.ones(ops["SIZE"]**2)])
        x, y = (matrix @ samples)[:2].reshape(2, ops["SIZE"], ops["SIZE"]) - center[:, None, None]
        if list(ops["MODEL_WIDTH"]) != plan["widths"]:
            raise ValueError("Frozen widths differ")
        return np.stack([ops["source"](x, y, width) for width in plan["widths"]])

    def collect(ops, star, cal, ch, packed, common, sums):
        if star not in cohort[ch]:
            return
        np = ops["np"]
        ideal = np.stack([ops["source"](ops["GX"], ops["GY"], width) for width in plan["widths"]])
        total = 200 * 2 * np.pi * np.array(plan["widths"])**2
        measure = ops["measure"]
        current_aperture = ops["AP"]
        try:
            for r in plan["radii"]:
                ops["AP"] = ops["R2"] <= r**2
                truth = measure(ideal, common)
                if truth is None or min(truth) <= 0:
                    raise ValueError("Missing or nonpositive reference on fixed cohort")
                for combo, real in packed.items():
                    sampled = sums[(cal, ch, *combo)]
                    if not np.array_equal(real[0], sampled[0]):
                        raise ValueError("Recovered support differs from real support")
                    image = np.divide(sampled[1:], sampled[:1], out=np.zeros_like(sampled[1:]),
                                      where=sampled[:1] > 1e-8)
                    ratio = measure(image, common) / truth
                    recovered[star, cal, ch, r, *combo] = (ratio, truth / total)
        finally:
            ops["AP"] = current_aperture

    hooks = {
        "    sums = {}": "    synthetic = {}\n    sums = {}",
        "        taps = {}": "        sample = model(ops, maps['mosaic'][i], centers['mosaic'])\n        taps = {}",
        '                    active, mask = ops["sampled_native"](data[None], valid, channel, mode)':
            '                    inject(ops, entry, sample, cal, channel, mode, valid, taps, synthetic)\n'
            '                    active, mask = ops["sampled_native"](data[None], valid, channel, mode)',
        "            flux = {label: {} for label in LABELS}":
            "            collect(ops, star, cal, ch, packed, common, synthetic)\n"
            "            flux = {label: {} for label in LABELS}",
    }
    for old, new in hooks.items():
        if source.count(old) != 1:
            raise ValueError("Frozen archive loop has changed")
        source = source.replace(old, new)
    scope = dict(__name__="frozen_transfer", inject=inject, model=model, collect=collect)
    exec(compile(source, str(path), "exec"), scope)
    if scope["main"](physical, archive) != expected:
        raise ValueError("Historical real report changed")
    np = runtime["np"]
    rows = []
    raw = {}
    modes = ("directCfa", "debayerFirst")
    for ch in "RGB":
        for r in plan["radii"]:
            for before in radius["result"][ch]["results"][str(r)]:
                cal, geo = before["calibration"], before["geometry"]
                key = f"{ch}-{r}-{cal}-{geo}"
                ratios = np.array([[[recovered[star, cal, ch, r, mode, geo, half][0]
                                    for half in (0, 1)] for mode in modes]
                                   for star in sorted(cohort[ch])])
                ideals = np.array([recovered[star, cal, ch, r, modes[0], geo, 0][1]
                                   for star in sorted(cohort[ch])])
                raw[key] = dict(ratios=ratios.tolist(), sampledIdealFraction=ideals.tolist())
                error = abs(100*(ratios-1))
                p90 = np.quantile(error, .9, axis=(0, 2))
                median = np.median(error, axis=(0, 2))
                signed = np.median(100*(ratios-1), axis=(0, 2))
                for i, width in enumerate(plan["widths"]):
                    difference = float(p90[1, i]-p90[0, i])
                    previous = before["debayerMinusDirectPp"]
                    rows.append(dict(channel=ch, radius=r, calibration=cal, geometry=geo,
                        width=width, stars=len(cohort[ch]), directP90=float(p90[0,i]),
                        debayerP90=float(p90[1,i]), recoveryDifferencePp=difference,
                        repeatabilityDifferencePp=previous, directionsAgree=bool(difference*previous>0),
                        medianAbsErrorPct=median[:,i].tolist(), medianSignedErrorPct=signed[:,i].tolist(),
                        idealFractionRange=[float(ideals[:,i].min()), float(ideals[:,i].max())]))
    summary = dict(schema="BKL046_M8M20_INJECTION_RADIUS_RESULT_V1", protocolSha256=PIN,
                   historicalReportReproduced=True, rows=rows,
                   starOrder={ch:sorted(ids) for ch,ids in cohort.items()},
                   nativeExecutions=0, scientificClosures=0)
    for name, result in (("riscontro", summary), ("campioni", raw)):
        with (output / (name+".json")).open("x", encoding="utf-8", newline="\n") as file:
            json.dump(result, file, sort_keys=True, indent=2 if name=="riscontro" else None, allow_nan=False)
            file.write("\n")


if __name__ == "__main__":
    main(*(Path(value) for value in sys.argv[1:]))
