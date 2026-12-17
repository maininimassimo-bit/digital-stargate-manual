from collections import Counter
from contextlib import ExitStack
from hashlib import file_digest, sha256
import json
from pathlib import Path
import sys


HERE = Path(__file__).parent
BANDS = ("g", "r")


def checked(path, expected):
    value = path.read_bytes()
    if sha256(value).hexdigest() != expected:
        raise ValueError(f"Pin differs: {path.name}")
    return value


def library(path, pin, virtual=None):
    context = {"__file__": str(virtual or path), "__name__": "pinned_dependency"}
    exec(compile(checked(path, pin), str(path), "exec"), context)
    return context


def inputs(base, pins, ccds):
    p455 = base / "BKL046-DECam-NGC2207-DELVE-v455"
    v455 = library(p455 / "verifica.py", pins["v455Code"])
    config = json.loads(checked(p455 / "protocollo.json", pins["v455Plan"]))
    p452 = base / "BKL046-DECam-NGC2207-stesso-sistema-v452"
    compare = library(p452 / "verifica.py", config["p452Code"])
    recipe = json.loads(checked(p452 / "protocollo.json", config["p452Plan"]))
    samples, spectra = compare["references"](recipe)
    pooled = samples.pop("pooled")
    assert set(pooled) == set(spectra) and len(pooled) == 303
    v455_report = json.loads(checked(p455 / "riscontro.json", pins["v455Result"]))
    engine = v455["catalogue_engine"](config)
    targets = {}
    for ccd, group in samples.items():
        engine["HERE"] = p455 / ccd
        matched, receipt = engine["catalog"](dict(config, nExpected=len(group)), group, "replay")
        assert dict(receipt, qualified=len(matched)) == v455_report["countsByCCD"][ccd]
        targets[ccd] = matched
    p444 = base / "BKL046-DECam-NGC2207-differenziale-v444"
    plan = json.loads(checked(p444 / "protocollo.json", pins["v444Plan"]))
    p443 = base / "BKL046-DECam-NGC2207-fotometria-v443"
    old = json.loads(checked(p443 / "riscontro.json", plan["v443Result"]))
    photographic = json.loads(checked(p443 / "protocollo.json", plan["v443Plan"]))
    p438 = base / "BKL046-DECam-NGC7793-SkyMapper-v438"
    optics = json.loads(checked(p438 / "protocollo.json", photographic["v438Plan"]))
    p405 = base / "BKL046-DECam-NGC1365-SkyMapper-v405/verifica.py"
    photo = library(p405, optics["catalogueAndWcs"], p443 / "verifica.py")
    p325 = base / "BKL046-DECam-cromatico-g-r-v325"
    evaluator = library(p325 / "misura.py", optics["aperture"])["evaluate"]
    aperture = json.loads(checked(p325 / "protocollo.json", optics["aperturePlan"]))
    coords = {}
    for ccd in ccds:
        row = old["catalogue"][ccd]
        checked(p443 / f"{ccd}.adql", row["querySha256"])
        checked(p443 / f"{ccd}.vot", row["replySha256"])
        _, available = photo["catalogue"](ccd, *row["box"], False)
        coords[ccd] = {r["id"]: r for r in available if r["id"] in samples[ccd]}
        assert coords[ccd].keys() == samples[ccd].keys()
        assert all({b: row[b] for b in BANDS} == samples[ccd][sid] for sid, row in coords[ccd].items())
    return compare, samples, spectra, targets, coords, photo, evaluator, aperture


def measure(report, night, coords, photo, evaluator, aperture):
    products = report["filesByNight"][night]
    folder = Path(report["archive"])
    by_ccd = {}
    with ExitStack() as stack:
        frames = {}
        for role, record in products.items():
            path = folder / record["file"]
            with path.open("rb") as stream:
                assert file_digest(stream, "sha256").hexdigest() == record["sha256"]
            frames[role] = stack.enter_context(photo["fits"].open(path, lazy_load_hdus=False, memmap=False))
        for ccd, stars in coords.items():
            rejects = Counter()
            raw = {}
            if not report["geometry"][ccd][night]["meetsIntraNightGate"]:
                by_ccd[ccd] = {"values": raw, "rejects": {"geometry": len(stars)}}
                continue
            zeros = report["zeroPoints"][night]
            if any(not zeros[b][ccd]["usable"] for b in BANDS):
                by_ccd[ccd] = {"values": raw, "rejects": {"missing_zero_point": len(stars)}}
                continue
            images = {}
            points = {}
            for band in BANDS:
                hdu = frames[band+"-sci"][ccd]
                wcs, (height, width), *_ = photo["geometry"](hdu.header)
                sat = min(hdu.header[key] for key in ("SATURATA", "SATURATB"))
                frame = (hdu.data, frames[band+"-dq"][ccd].data, sat, {})
                images[band] = (frame, width, height)
                points[band] = wcs.all_world2pix([[s["ra"], s["dec"]] for s in stars.values()], 0)
            for i, sid in enumerate(stars):
                measurement = {}
                for band in BANDS:
                    frame, width, height = images[band]
                    pos = points[band][i]
                    x, y = pos
                    if not (24 <= x < width-24 and 24 <= y < height-24):
                        rejects[f"{band}:edge"] += 1
                        break
                    estimates, _ = evaluator(frame, pos, aperture)
                    value = estimates.get("fixed-0", {})
                    if "instrumentalMag5" not in value:
                        rejects[f"{band}:"+value.get("abstained", "unavailable")] += 1
                        break
                    measurement[band] = value["instrumentalMag5"] + zeros[band][ccd]["magzero"]
                if len(measurement) == 2:
                    raw[sid] = measurement
            assert len(raw) + sum(rejects.values()) == len(stars)
            by_ccd[ccd] = {"values": raw, "rejects": dict(rejects)}
    return by_ccd


def score(compare, measured, samples, spectra, targets):
    variants = [key for key in next(iter(spectra.values())) if key.startswith("DR4-figure")]
    output = {}
    for variant in variants:
        refs = compare["matched"](samples, spectra, variant, "reference")
        output[variant] = {}
        for night, detectors in measured.items():
            values = {ccd: row["values"] for ccd, row in detectors.items()}
            trials = {}
            for ccd, by_star in values.items():
                hold = {sid: mag for sid, mag in by_star.items() if sid in targets[ccd]}
                donors = {name: len(mags) for name, mags in values.items() if name != ccd}
                if len(hold) < 3 or min(donors.values()) < 3:
                    trials[ccd] = {"state": "INSUFFICIENT_SUPPORT", "held": len(hold), "donors": donors}
                    continue
                shift = compare["offsets"](values, refs, ccd, "transported")
                target = {sid: {"DELVE": targets[ccd][sid]} for sid in hold}
                methods = {"raw": {}, "gOnly": {"g": shift["g"]}, "rOnly": {"r": shift["r"]}, "both": shift}
                metrics = {m: compare["rms"](hold, target, "DELVE", p) for m, p in methods.items()}
                raw, r = metrics["raw"], metrics["rOnly"]
                assert r["g"] == raw["g"]
                trials[ccd] = {"state": "DESCRIPTIVE", "held": len(hold), "donors": donors, "rms": metrics,
                               "primaryMet": all(r[b] < raw[b] for b in ("r", "pairedColor"))}
            output[variant][night] = trials
    return output


def main(destination):
    protocol = (HERE / "protocollo.json").read_bytes()
    plan = json.loads(protocol)
    pin_bytes = (HERE / "riferimenti-misura.json").read_bytes()
    pins = json.loads(pin_bytes)
    report = json.loads(checked(HERE / "riscontro.json", pins["fitsResult"]))
    assert report["protocolSha256"] == sha256(protocol).hexdigest()
    args = inputs(HERE.parent, pins, plan["detectors"])
    compare, samples, spectra, targets, coords, photo, evaluator, aperture = args
    measured = {night: measure(report, night, coords, photo, evaluator, aperture) for night in plan["chosenOrder"]}
    results = score(compare, measured, samples, spectra, targets)
    support = {night: {ccd: {"paired": len(row["values"]), "rejects": row["rejects"]}
                       for ccd, row in detectors.items()} for night, detectors in measured.items()}
    summary = {}
    for variant, nights in results.items():
        cells = [cell for group in nights.values() for cell in group.values()]
        summary[variant] = {"evaluated": sum(cell["state"] == "DESCRIPTIVE" for cell in cells),
                            "primaryMet": sum(cell.get("primaryMet", False) for cell in cells), "planned": len(cells)}
    result = {"schema": "BKL046_NGC2207_PROSPECTIVE_R_RESULT_V1", "protocolSha256": sha256(protocol).hexdigest(),
              "inputPinsSha256": sha256(pin_bytes).hexdigest(), "support": support, "cases": results,
              "summary": summary, "nativeStarted": False, "scientificClosures": 0}
    with Path(destination).open("x", encoding="utf-8", newline="\n") as out:
        json.dump(result, out, sort_keys=True, indent=2, allow_nan=False)
        out.write("\n")


if __name__ == "__main__":
    main(sys.argv[1])

