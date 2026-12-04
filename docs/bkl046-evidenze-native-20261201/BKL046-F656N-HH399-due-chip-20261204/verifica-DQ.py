from ast import FunctionDef, parse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys
import warnings

HERE = Path(__file__).parent
ROOT = HERE.parent
PREVIOUS = ROOT / "BKL046-F656N-censimento-pose-dirette-20261204/HH399-tutte-le-date"
DQ_HELPER = ROOT / "BKL046-F656N-NGC6440-DQ-selezione-20261204/seleziona.py"
DQ_SHA = "869507c34581557505b879c4c3cd052c7402a18d9ec0916876e89f1e49b06e4e"


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def main():
    report, plan_pin, intake_pin = sys.argv[1:]
    intake = runpy.run_path(str(HERE / "acquisisci-DQ.py"))
    load = intake["load"]
    plan = load(HERE / "protocollo-DQ.json", plan_pin)
    manifest = load(HERE / "ingressi-DQ.json", intake_pin)
    require(manifest["protocolSha256"] == plan_pin, "MANIFEST_SCOPE")
    previous = load(PREVIOUS / "riscontro.json", intake["CENSUS"])
    require(plan["censusSha256"] == intake["CENSUS"], "CENSUS_SCOPE")
    radii = tuple(plan["supportRadiiPixel"])
    code = DQ_HELPER.read_bytes()
    require(sha256(code).hexdigest() == DQ_SHA, "DQ_HELPER")
    helper = runpy.run_path(str(HERE / "verifica.py"))
    require(sha256(helper["HELPER"].read_bytes()).hexdigest() == helper["HELPER_SHA"], "CHIP_ONE_HELPER")
    tools = runpy.run_path(str(helper["HELPER"]))
    sys.path[:0] = [str(tools["ASTRO"]), str(tools["SCIPY"])]
    import numpy as np
    from astropy.io import fits
    from astropy.wcs import FITSFixedWarning, WCS

    args = sys.argv
    try:
        sys.argv = [args[0], str(ROOT), str(tools["ASTRO"])]
        module = tools["module"]
        geo = module("BKL046-F656N-geometria-trasferimento-v711/geometria.py", tools["GEO"])
        selector = module("BKL046-F656N-NGC6440-intervalli-profilo-v710/verifica.py", tools["SELECTOR"])
        split = module("BKL046-F656N-30Dor-profilo-stellare-v707/profili.py", tools["PROFILES"])["split"]
    finally:
        sys.argv = args
    yy, xx = np.mgrid[-7:8, -7:8]
    isolated = {"np": np, "xx": xx, "yy": yy, "RING": radii, "require": require}
    dq_function = next(node for node in parse(code).body
                       if isinstance(node, FunctionDef) and node.name == "mask_support")
    exec(compile("".join(code.decode().splitlines(keepends=True)[dq_function.lineno-1:dq_function.end_lineno]),
                 str(DQ_HELPER), "exec"), isolated)
    masks = isolated["mask_support"]
    files = {row["root"]: row for row in manifest["files"]}
    require(sorted(files) == sorted(previous["exposures"]), "EXPOSURE_SCOPE")
    for key, row in files.items():
        path = HERE / f"{key}-flc.fits"
        require(path.stat().st_size == row["bytes"] and intake["digest"](path) == row["sha256"]
                and row["headerSha256"] == previous["exposures"][key]["sha256"], "FLC_PIN")

    def get_frame(key, stars):
        out = {}
        with fits.open(HERE / f"{key}-flc.fits", memmap=True, do_not_scale_image_data=True) as hd:
            for version in (1, 2):
                sci, dq = hd["SCI", version], hd["DQ", version]
                chip = sci.header["CCDCHIP"]
                require(dq.shape == sci.shape and dq.header["BITPIX"] == 16
                        and dq.header.get("BSCALE", 1) == 1
                        and dq.header.get("BZERO", 0) in (0, 32768), "DQ_LAYOUT")
                with warnings.catch_warnings():
                    warnings.filterwarnings("ignore", category=FITSFixedWarning)
                    wcs = WCS(sci.header, hd).celestial
                xy, inside = geo["project"](stars, (wcs, tuple(reversed(sci.shape)),
                                                   {"mjd": hd[0].header["EXPSTART"]}))
                dq_values = np.asarray(dq.data, dtype=np.int32) + dq.header.get("BZERO", 0)
                out[chip] = xy, inside, masks(dq_values, xy, inside)
        require(set(out) == {1, 2}, "CHIP_SCOPE")
        return out

    rows = []
    cached = {}
    for group in previous["pointings"]:
        pin = group["gaiaSha256"]
        require(group["sharedGaiaWith30Dor"] == 0, "TRAINING_OVERLAP")
        _, stars, _ = selector["catalogue"](PREVIOUS / f"{group['datasets'][0].lower()}-gaia.json", pin)
        for pair in group["pairs"]:
            a, b = pair["exposures"]
            images = []
            for key in (a, b):
                if (pin, key) not in cached:
                    cached[pin, key] = get_frame(key, stars)
                images.append(cached[pin, key])
            totals = {}
            covered = []
            for chip in (1, 2):
                _, inside_a, masks_a = images[0][chip]
                xy_b, inside_b, masks_b = images[1][chip]
                shared = inside_a & inside_b
                covered.append(shared)
                by_radius = {"geometric": shared}
                by_radius.update({str(r): shared & masks_a[r] & masks_b[r] for r in radii})
                totals[chip] = {
                    r: [counts[n] for n in range(3)]
                    for r, valid in by_radius.items()
                    for counts in [Counter(split(xy) for xy in xy_b[valid])]
                }
            require(not np.any(covered[0] & covered[1]), "DUPLICATE_SOURCE")
            pooled = {r: [x+y for x, y in zip(totals[1][r], totals[2][r], strict=True)]
                      for r in totals[1]}
            rows.append({"pair": [a, b], "byChip": totals, "pooled": pooled})
    rows.sort(key=lambda row: row["pair"])
    require([row["pair"] for row in rows] == plan["pairs"], "PAIR_SCOPE")
    summary = {}
    for radius in rows[0]["pooled"]:
        best = min(rows, key=lambda row: (-min(row["pooled"][radius]), -sum(row["pooled"][radius]), row["pair"]))
        summary[radius] = {"pair": best["pair"], "best": best["pooled"][radius],
                           "pairsAtThreshold": sum(min(row["pooled"][radius]) >= plan["minimumPerGroup"]
                                                   for row in rows)}
    result = {"planSha256": plan_pin, "intakeSha256": intake_pin, "dqHelperSha256": DQ_SHA,
              "rows": rows, "summary": summary, "fullFitsWcs": True,
              "photometryQualified": False, "crossChipCalibrationQualified": False}
    raw = (json.dumps(result, indent=2, sort_keys=True) + "\n").encode()
    with Path(report).open("xb") as file:
        file.write(raw)
    print(json.dumps({"summary": summary, "sha256": sha256(raw).hexdigest()}))


if __name__ == "__main__":
    main()