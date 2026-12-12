import ast
import hashlib
from io import BytesIO
import json
from pathlib import Path
import sys
import tarfile

import numpy as np


HERE = Path(__file__).parent


def read(path, digest):
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError(f"Pin differs: {path.name}")
    return data


def derive(plan):
    wheel = HERE / "pypng-0.20220715.0-py3-none-any.whl"
    read(wheel, plan["pngWheelSha256"])
    sys.path.insert(0, str(wheel))
    import png

    source = HERE / "source.tar.gz"
    with tarfile.open(fileobj=BytesIO(read(source, plan["sourceSha256"]))) as tar:
        member, = [entry for entry in tar.getmembers() if entry.name == plan["figureMember"]]
        assert member.isfile()
        figure = tar.extractfile(member).read()
    assert hashlib.sha256(figure).hexdigest() == plan["figureSha256"]
    width, height, rows, _ = png.Reader(bytes=figure).asRGBA8()
    assert (width, height) == (1600, 600)
    array = np.asarray(list(rows), dtype=np.uint8).reshape(height, width, 4)
    assert np.all(array[:, :, 3] == 255)
    baseline = plan["yZero"]
    curves = {}
    diagnostics = {}
    for band, (lo, hi) in plan["regions"].items():
        rgb = array[65:baseline-2, lo:hi+1, :3]
        mask = np.logical_or.reduce([np.all(rgb == colour, axis=-1) for colour in plan["fill"][band]])
        enough = mask.sum(axis=0) >= plan["minFillPixels"]
        xx = np.arange(lo, hi+1)
        good = xx[enough]
        assert good.size > 200 and lo < good[0] < good[-1] < hi
        detected = np.argmax(mask[:, enough], axis=0) + 65
        yy = np.interp(xx, np.r_[lo, good, hi], np.r_[baseline, detected, baseline])
        curves[band] = (xx, yy)
        diagnostics[band] = {"detectedColumns": int(good.size), "firstColumn": int(good[0]),
                             "lastColumn": int(good[-1]), "maxInternalGapPx": int(np.diff(good).max()-1)}
    return curves, diagnostics


def weights(plan, trace, xp, runner):
    out = {}
    x0, x1 = plan["xTicks"]
    l0, l1 = plan["waveNm"]
    y0 = plan["yZero"]
    nodes, gauss = np.polynomial.legendre.leggauss(8)
    for dx, dy in plan["pixelPerturbations"]:
        key = "DR4-figure" if dx == dy == 0 else f"DR4-figure-{dx:+d}-{dy:+d}"
        out[key] = {}
        for band, (pixels, top) in trace.items():
            wave = l0 + (pixels + dx - x0) * (l1-l0) / (x1-x0)
            curve = np.maximum(0, (y0-top+dy) * 0.5/(y0-plan["yHalf"]))
            curve[[0, -1]] = 0
            assert np.all(np.diff(wave) > 0) and xp["GRID"][0] <= wave[0] < wave[-1] <= xp["GRID"][-1]
            width = np.diff(wave)[:, None] / 2
            x = wave[:-1, None] + width * (1 + nodes)
            ab = 3631e-26 * 299792458. * 1e9 / x**2
            denom = float(np.sum(width*gauss*x*np.interp(x, wave, curve)*ab))
            out[key][band] = (runner["design_weights"]([(wave, curve)], xp["GRID"], 8), denom)
    return out


def main(destination):
    loaded = (HERE / "protocollo.json").read_bytes()
    digest = hashlib.sha256(loaded).hexdigest()
    plan = json.loads(loaded)
    trace, diagnostics = derive(plan)
    prev = HERE.parent / "BKL046-DECam-NGC2207-bande-v450"
    source = read(prev / "verifica.py", plan["v450Code"]).decode()
    prior = json.loads(read(prev / "riscontro.json", plan["v450Result"]))
    read(prev / "protocollo.json", plan["v450Plan"])
    tree = ast.parse(source)
    tree.body = [node for node in tree.body if not isinstance(node, ast.If)]
    context = {"__file__": str(prev / "verifica.py"), "__name__": "pinned_v450"}
    exec(compile(tree, str(prev / "verifica.py"), "exec"), context)

    def augmented(base, old, synth_plan, settings, xp, runner):
        originals = context["sky_curves"](base, old, synth_plan, settings, xp, runner)
        return originals, weights(plan, trace, xp, runner)

    def summarize(decompose, samples, made, models, added):
        output = {}
        for key in ["legacySkyMapper", *added]:
            view = {sid: {**values, "legacySkyMapper": values[key]} for sid, values in made.items()}
            output[key] = {model: {ccd: decompose(group, view, model) for ccd, group in samples.items()}
                           for model in models}
        return output

    run, = (node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == "run")
    body = ast.get_source_segment(source, run)
    substitutions = {
        'weights["legacySkyMapper"] = sky_curves(base, legacy / "verifica.py", plan, settings, xp, runner)':
            'weights["legacySkyMapper"], added = augmented(base, legacy / "verifica.py", plan, settings, xp, runner)\n    weights.update(added)',
        'result = {model: {key: decompose(group, made, model) for key, group in samples.items()}\n              for model in ("reference", "instrumentOnly")}':
            'result = summarize(decompose, samples, made, ("reference", "instrumentOnly"), added)',
        'synth["report"](Path(destination),': 'return (',
    }
    for old, new in substitutions.items():
        assert body.count(old) == 1
        body = body.replace(old, new)
    context.update(augmented=augmented, summarize=summarize)
    exec(compile(body, str(prev / "verifica.py"), "exec"), context)
    data = context["run"](None)
    assert data["stars"] == plan["expectedStars"]
    result = data["result"]
    assert result.pop("legacySkyMapper") == prior["result"]
    central = result["DR4-figure"]["reference"]["pooled"]
    envelope = {}
    for term in central:
        envelope[term] = {}
        for band in central[term]:
            values = [variant["reference"]["pooled"][term][band]["mean"] for variant in result.values()]
            envelope[term][band] = [min(values), max(values)]
    data.update(schema="BKL046_DECAM_NGC2207_DR4_FIGURE_RESULT_V1", protocolSha256=digest,
                trace=diagnostics, legacySkyMapperPassbands=False, legacyReplayIdentical=True,
                referencePooledMeanEnvelope=envelope, rasterFigureApproximation=True)
    with Path(destination).open("x", encoding="utf-8", newline="\n") as out:
        json.dump(data, out, sort_keys=True, indent=2, allow_nan=False)
        out.write("\n")


if __name__ == "__main__":
    main(sys.argv[1])
