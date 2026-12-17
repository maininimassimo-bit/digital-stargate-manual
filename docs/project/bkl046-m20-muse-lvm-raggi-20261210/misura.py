"""Vary only the MUSE spatial support in the frozen v496 aperture comparison."""

from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parent
PLAN = "227f233659ef0d66d0b92536b533308673c080d988788094221f609580cdd91a"
SOURCE = "a50e66653a17b97089735dbbd70520436634b8090553f036dd8fc3b9be46b377"
REFERENCE = "4351870d832cf56f87ede242f956e3262344c037d0c1f25562ce6b5ab8211680"
GEOMETRIES = ((0, 9), (0, 12), (0, 15), (12, 17.65))


def build_extractor(exact_source, namespace):
    source = exact_source.decode().split("\ndef muse_data(", 1)[1].split("\ndef lvm_data(", 1)[0]
    source = "def muse_data(" + source
    edits = {
        "muse_data(file, identifier, center)": "radial_data(file, identifier, center, inner, outer)",
        "aperture=WCS(hdr).celestial.pixel_to_world(x,y).separation(center).arcsec<=17.65":
            "radius=WCS(hdr).celestial.pixel_to_world(x,y).separation(center).arcsec\n"
            "        aperture=(radius<=outer) if inner==0 else (radius>inner)&(radius<=outer)",
        "np.pi*17.65**2": "np.pi*(outer**2-inner**2)",
    }
    for before, after in edits.items():
        if source.count(before) != 1:
            raise ValueError("Pinned MUSE extraction differed")
        source = source.replace(before, after)
    scope = dict(namespace)
    exec(compile(source, "pinned_muse_radial_extractor", "exec"), scope)
    return scope["radial_data"]


def measure(data, integrate, center):
    wave, flux, variance, lines, _ = data
    realigned = lines + (center - lines[1])
    args = (wave, flux, variance, realigned)
    return {"nominal": integrate(*args, 1, 6.5, 4.5, 0, False),
            "trials": [integrate(*args, degree, 6.5, width, offset, False)
                       for degree, width, offset in product((1, 2), (3.75, 4.5, 5.), (-.5, 0., .5))]}


def main():
    if sha256((ROOT / "PROTOCOLLO.md").read_bytes()).hexdigest() != PLAN:
        raise ValueError("Frozen aperture protocol changed")
    source = ROOT.parent / "BKL046-M20-MUSE-LVM-Doppietto-20261210/misura.py"
    code = source.read_bytes()
    if sha256(code).hexdigest() != SOURCE:
        raise ValueError("Frozen v496 source changed")
    source_text = code.decode()
    hook = '    replayed = api["main"](cutouts, lvm, integrator, control)'
    collect = '        collected.append({"nominal": baseline_result, "trials": trials})'
    function = "def compare(muse, lvm):"
    if any(source_text.count(text) != 1 for text in (hook, collect, function)):
        raise ValueError("v496 hook missing")
    alternates = []
    comparisons = []

    def install(namespace, exact_source):
        radial = build_extractor(exact_source, namespace)
        original = namespace["muse_data"]

        def capture(file, identifier, center):
            baseline = original(file, identifier, center)
            rows = []
            for inner, outer in GEOMETRIES:
                try:
                    data, coverage, pixels = radial(file, identifier, center, inner, outer)
                except (ValueError, KeyError) as error:
                    rows.append({"inner": inner, "outer": outer, "status": "coverage-refused",
                                 "reason": str(error)})
                else:
                    rows.append({"inner": inner, "outer": outer, "status": "measured",
                                 "coverage": coverage, "pixels": pixels, "data": data})
            alternates.append(rows)
            return baseline

        namespace["muse_data"] = capture

    def compare(muse, lvm):
        original_compare = scope["original_compare"]
        rows = alternates[len(comparisons)]
        records = []
        for row in rows:
            entry = {key: value for key, value in row.items() if key != "data"}
            if row["status"] == "measured":
                try:
                    alt = measure(row["data"], muse["integrate"], muse["nominal"]["centroidHalphaAngstrom"])
                    entry["ratios"] = original_compare(alt, lvm)
                except ValueError as error:
                    entry.update(status="spectral-refused", reason=str(error))
            records.append(entry)
        comparisons.append(records)
        return original_compare(muse, lvm)

    raw_root, runtime, output = sys.argv[1:]
    output = Path(output)
    replay = output.with_name(output.stem + "-v496.json")
    sys.argv = [str(source), raw_root, runtime, str(replay)]
    scope = {"__file__": str(source), "__name__": "__main__", "compare": compare, "install": install}
    hooked = source_text.replace(function, "def original_compare(muse, lvm):")
    hooked = hooked.replace(collect, collect.replace('"trials": trials', '"trials": trials, "integrate": integrate'))
    hooked = hooked.replace(hook, '    install(namespace, checked(source, SOURCE))\n' + hook)
    exec(compile(hooked, str(source), "exec"), scope)
    raw = replay.read_bytes()
    if sha256(raw).hexdigest() != REFERENCE:
        raise ValueError("Exact v496 replay failed")
    pairs = json.loads(raw)["apertures"]
    apertures = [{**pair, "radialVariants": rows} for pair, rows in zip(pairs, comparisons, strict=True)]
    report = {"schema": "BKL046_M20_MUSE_LVM_RADIAL_APERTURE_V1",
              "protocolSha256": PLAN, "exactReplaySha256": REFERENCE, "apertures": apertures,
              "scientificClosures": 0, "nativeExecutions": 0}
    with output.open("x", encoding="utf-8", newline="\n") as file:
        json.dump(report, file, indent=2, sort_keys=True, allow_nan=False)
        file.write("\n")


if __name__ == "__main__":
    main()
