"""Measure controlled compact-source transmission at the DeMCELS Eq. 6 boundary."""
import json
from hashlib import sha256
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

runtime, scipy, archive, baseline, out = map(Path, sys.argv[1:])
driver = baseline / "verifica.py"
pins = {
    "verifica.py": "3b623ff2f7b720b23c2b88860d2f4ddfd2df4bdeefb4cfbac48d8d7032b464ef",
    "riscontro.json": "ed63b30fb1a33fa194715903e517afb59babbbe39f971ffcadbdbcdf3c9cd198".lower(),
}
for name, digest in pins.items():
    if sha256((baseline / name).read_bytes()).hexdigest() != digest:
        raise ValueError(f"{name} fingerprint differs")

# Model amplitudes are defined on the sampled, smoothed grid in the input map units.
cases = {
    "lineOnly": (0., 0., 1.2),
    "flatContinuum": (2., 0., 1.2),
    "rBrighter10pct": (2., .1, 1.2),
    "rFainter10pct": (2., -.1, 1.2),
    "rNarrower": (2., 0., .9),
    "rBroader": (2., 0., 1.5),
}
rows = []


def equation(n662, r, n673):
    return n662 - (1480*r - 160*n662 - 100*n673)/1220


def measure(s):
    np = s["np"]
    r2 = (s["xx"]-s["x"])**2 + (s["yy"]-s["y"])**2
    a, b = s["a"], s["b"]
    n662, r, n673 = s["ha"], s["r"], s["items"][s["mode"]]

    def profile(fwhm):
        q = np.exp(-4*np.log(2)*r2/fwhm**2)
        return q/q.sum()

    shape = profile(1.2)
    amplitude = max(float(np.max(np.abs(n662[a | b]))), 1.) * 10

    def contrast(im, ring):
        return float(im[a].mean() - ring(im[b]))

    recovered = {}
    base = equation(n662, r, n673)
    ideal = (1380/1220)*amplitude*shape
    np.testing.assert_array_equal(base, s["maps"][s["mode"]])
    for name, (level, r_offset, r_width) in cases.items():
        add_n662 = amplitude*(1+level)*shape
        add_r = amplitude*level*(1+r_offset)*profile(r_width)
        add_n673 = amplitude*level*shape
        expected = equation(add_n662, add_r, add_n673)
        perturbed = equation(n662+add_n662, r+add_r, n673+add_n673)
        measured = perturbed-base
        np.testing.assert_allclose(measured[a | b], expected[a | b],
                                   atol=amplitude*1e-14, rtol=0.)
        ratios = {}
        for label, reducer in (("mean", np.mean), ("median", np.median)):
            delta = contrast(perturbed, reducer)-contrast(base, reducer)
            line = contrast(base+ideal, reducer)-contrast(base, reducer)
            if line <= 0:
                raise ValueError("Nonpositive line-only reference")
            ratios[label] = delta/line
        if name in {"lineOnly", "flatContinuum"}:
            np.testing.assert_allclose(list(ratios.values()), 1., atol=1e-11, rtol=0.)
        recovered[name] = ratios
    rows.append(dict(radius=s["radius"], kernel=s["label"], tile=s["tile"], n673=s["mode"],
                     aperturePixels=int(a.sum()), ringPixels=int(b.sum()),
                     injectedLineAmplitude=amplitude,
                     apertureProfileFraction={str(w): float(profile(w)[a].sum())
                                              for w in (.9, 1.2, 1.5)},
                     ratioToLineOnly=recovered))


source = driver.read_text(encoding="utf-8-sig")
needle = '            med = {key:float(v[a].mean()-np.median(v[b])) for key,v in maps.items()}'
if source.count(needle) != 1:
    raise ValueError("Equation stage differs")
hook = '            for mode in ("N673.t060","N673.t400"):\n                measure(locals())\n'
with TemporaryDirectory(dir=out.parent) as tmp:
    replay = Path(tmp) / "baseline.json"
    sys.argv = [str(driver), str(runtime), str(scipy), str(archive), str(replay)]
    exec(compile(source.replace(needle, hook + needle), str(driver), "exec"),
         {"__file__": str(driver), "measure": measure})
    if replay.read_bytes() != (baseline / "riscontro.json").read_bytes():
        raise ValueError("Archived baseline failed bitwise replay")
if len(rows) != 16:
    raise ValueError(f"Expected 16 matched contexts, got {len(rows)}")
with out.open("x", encoding="utf-8", newline="\n") as f:
    json.dump(dict(schema="BKL046_DEMCELS_EQ6_COMPACT_RESPONSE_V1", pins=pins,
                   cases=cases, rows=rows, baselineReplayed=True, nativeExecutions=0,
                   scientificClosures=0), f, indent=2, sort_keys=True, allow_nan=False)
    f.write("\n")