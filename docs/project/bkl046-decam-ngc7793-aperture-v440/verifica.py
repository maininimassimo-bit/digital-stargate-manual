from collections import Counter
from contextlib import ExitStack
from hashlib import file_digest, sha256
import ast
import json
from pathlib import Path
from statistics import median
import sys


HERE = Path(__file__).parent
PLAN = "3128261b124e8fc93ccfadc53b9697e8b38b011a65c2322b09ae9d4419020e97"
FITS = Path(r"U:\coordinatore-r4-bkl046\BKL046-DECam-NGC7793-FITS-v437")
BANDS = ("g", "r")


def checked(path, expected):
    value = path.read_bytes()
    if sha256(value).hexdigest() != expected:
        raise ValueError(f"Pin differs: {path.name}")
    return value


def loaded(path, pin):
    return json.loads(checked(path, pin))


def library(path, pin, virtual=None):
    ns = {"__file__": str(virtual or path), "__name__": "pinned_dependency"}
    exec(compile(checked(path, pin), str(path), "exec"), ns)
    return ns


def metrics(values, shift, fitter):
    raw = {sid: {**v, "pairedColor": v["g"]-v["r"]} for sid, v in values.items()}
    corrected = {sid: {"g": v["g"]-shift, "r": v["r"], "pairedColor": v["g"]-shift-v["r"]}
                 for sid, v in values.items()}
    a, b = fitter(raw), fitter(corrected)
    assert a["r"] == b["r"]
    return {"raw": a, "adjusted": b, "passes": all(b[k] < a[k] for k in ("g", "pairedColor"))}


def measure(frames, band, ccd, stars, geometry, original, wide, settings, plan):
    image = frames[band+"-sci"]
    hdu = image[ccd]
    wcs = geometry(hdu.header)[0]
    saturation = min(hdu.header[key] for key in ("SATURATA", "SATURATB"))
    frame = (hdu.data, frames[band+"-dq"][ccd].data, saturation, {})
    zero = hdu.header.get("MAGZERO", image[0].header["MAGZERO"])
    points = wcs.all_world2pix([[s["ra"], s["dec"]] for s in stars], 0)
    baseline, values, missing = {}, {}, {}
    for star, pos in zip(stars, points, strict=True):
        sid = star["id"]
        reference = zero-star[band]
        baseline[sid] = original(frame, pos, settings)[0]["fixed-0"]["instrumentalMag5"] + reference
        values[sid], missing[sid] = {}, {}
        for annulus in plan["annuli"]:
            label = "-".join(map(str, annulus))
            observed, failures = wide(frame, pos, annulus)
            values[sid][label] = {radius: value+reference for radius, value in observed.items()}
            missing[sid][label] = failures
    return baseline, values, missing


def summarize(known, data, shift, plan, fitter):
    results = []
    baseline = {sid: row["raw"] for sid, row in known.items()}
    for annulus in plan["annuli"]:
        label = "-".join(map(str, annulus))
        for radius in map(str, plan["radii"]):
            paired = {sid: {b: data[b][1][sid][label][radius] for b in BANDS}
                      for sid in known if all(radius in data[b][1][sid][label] for b in BANDS)}
            row = {"annulus": label, "radius": int(radius), "paired": len(paired),
                   "bandAbstentions": {b: dict(Counter(data[b][2][sid][label][radius] for sid in known
                                          if radius in data[b][2][sid][label])) for b in BANDS}}
            row["status"] = "DESCRIPTIVE" if len(paired) >= 3 else "INSUFFICIENT_SUPPORT"
            if len(paired) >= 3:
                row["originalF5SameStars"] = metrics({sid: baseline[sid] for sid in paired}, shift, fitter)
                row["expanded"] = metrics(paired, shift, fitter)
            colors = [(v["g"]-v["r"])-(baseline[sid]["g"]-baseline[sid]["r"]) for sid, v in paired.items()]
            row["medianCombinedColorShift"] = median(colors) if colors else None
            if radius != "5":
                shifts = [(v["g"]-v["r"])-(data["g"][1][sid][label]["5"]-data["r"][1][sid][label]["5"])
                          for sid, v in paired.items()]
                row["medianRadiusOnlyColorShift"] = median(shifts) if shifts else None
            results.append(row)
    return results


def run(destination):
    base = HERE.parent
    plan = loaded(HERE / "protocollo.json", PLAN)
    previous = base / "BKL046-DECam-NGC7793-SkyMapper-v438"
    result = loaded(previous / "riscontro.json", plan["v438Result"])
    previous_plan = loaded(previous / "protocollo.json", plan["v438Plan"])
    assert result["accepted"] == len(result["stars"]) == 69
    assert result["protocolSha256"] == plan["v438Plan"]
    acquisition = loaded(base / "BKL046-DECam-nuovi-campi-v437/acquisizione.json", plan["v437Acquisition"])
    overlapping = loaded(base / "BKL046-DECam-nuovi-campi-v437/riscontro-geometria.json", previous_plan["geometry"])
    helper = base / "BKL046-DECam-NGC1365-SkyMapper-v405/verifica.py"
    photo = library(helper, previous_plan["catalogueAndWcs"], previous / helper.name)
    np, fits, geom = (photo[name] for name in ("np", "fits", "geometry"))
    aperture = base / "BKL046-DECam-cromatico-g-r-v325"
    original = library(aperture / "misura.py", previous_plan["aperture"])
    settings = loaded(aperture / "protocollo.json", previous_plan["aperturePlan"])
    fitter = library(base / "BKL046-DECam-SkyMapper-CCD-escluso-v410/verifica.py", previous_plan["heldCcd"])
    source_file = base / "BKL046-DECam-apertura-estesa-v395/verifica.py"
    source = ast.parse(checked(source_file, plan["radiusEstimator"]))
    function, = (node for node in source.body if isinstance(node, ast.FunctionDef) and node.name == "measure")
    ky, kx = np.mgrid[-23:24, -23:24]
    sub = (np.arange(plan["subpixel"])+0.5)/plan["subpixel"]-0.5
    variants = {"np": np, "plan": plan, "ky": ky, "kx": kx, "sub": sub, "lib": original}
    exec(compile(ast.Module(body=[function], type_ignores=[]), str(source_file), "exec"), variants)

    folds = []
    with ExitStack() as stack:
        frames = {}
        for name, row in acquisition["files"].items():
            file = FITS / row["file"]
            with file.open("rb") as stream:
                assert file_digest(stream, "sha256").hexdigest() == row["sha256"]
            frames[name] = stack.enter_context(fits.open(file, lazy_load_hdus=False, memmap=False))
        for fold in result["folds"]:
            ccd = fold["heldDetector"]
            for extension, key in (("adql", "querySha256"), ("vot", "replySha256")):
                checked(previous / f"{ccd}.{extension}", result["catalogues"][ccd][key])
            _, candidates = photo["catalogue"](ccd, *overlapping["detectors"][ccd]["intersection"], False)
            known = {sid: s for sid, s in result["stars"].items() if s["ccd"] == ccd}
            stars = [s for s in candidates if s["id"] in known and s["objectId"] == known[s["id"]]["objectId"]]
            assert len(stars) == len(known) == fold["testStars"]
            data = {b: measure(frames, b, ccd, stars, geom, original["evaluate"], variants["measure"], settings, plan)
                    for b in BANDS}
            for sid, row in known.items():
                assert all(abs(data[b][0][sid]-row["raw"][b]) < 1e-10 for b in BANDS)
            comparison = summarize(known, data, fold["trainedOffsets"]["g"], plan, fitter["metrics"])
            folds.append({"heldDetector": ccd, "originalStars": len(known), "comparison": comparison})
    with Path(destination).open("x", encoding="utf-8", newline="\n") as file:
        json.dump({"schema": "BKL046_DECAM_NGC7793_APERTURE_RESULT_V1", "protocolSha256": PLAN,
                   "field": result["field"], "exposures": result["exposures"], "originalStarsReproduced": 69,
                   "folds": folds, "nativeStarted": False, "scientificClosures": 0},
                  file, indent=2, sort_keys=True, allow_nan=False)
        file.write("\n")


if __name__ == "__main__":
    run(sys.argv[1])

