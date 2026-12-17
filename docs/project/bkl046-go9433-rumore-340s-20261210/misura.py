"""Repeat v488 on two additional physical GO9433 exposures."""

from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys


ROOT = Path(__file__).resolve().parent
PLAN = "7cd0009e81a216a63737ddd3c5f491d9a8da67bb0251ec0cdec29e170b172961"
GEOMETRY = "1a0abd7e4a8b28579a773664e68c4b93f157f502b08389d6f1714a2e40ebf5fc"
SHORT = "338131d8f502e1920419d96d7a872aa6e220fbb174ca4d3a2eaf49ac514e5f9f"
LONG = {1079: ("j6mf01b1q", "first", "sourceExtension"),
        1152: ("j6mf95l4q", "second", "targetExtension")}
WIDE_PLAN = "dbe3402d882213dafc7b6aae9d3b6b99e27da825c4a9e92e3ff11c3e12be0e2c"


def main():
    wide = sys.argv[-1] == "--wide"
    archive, raw_a8, runtime, scipy, output = map(Path, sys.argv[1:-1] if wide else sys.argv[1:])
    sys.path[:0] = [str(runtime), str(scipy)]
    from scipy.ndimage import binary_dilation

    geometry = ROOT.parent / "BKL046-GO9433-Rumore-Geometrie-20261210"
    predecessor = ROOT.parent / "BKL046-GO9433-Rumore-Covarianza-20261210"
    source_noise = predecessor / "misura.py"
    if sha256(source_noise.read_bytes()).hexdigest() != "8e98f11daf221921df7e44f48b0ba54a0c52d395e4a2c613cdb67402bb38d360":
        raise ValueError("Pinned v487 source changed")
    noise = runpy.run_path(str(source_noise))
    checked = noise["checked"]
    checked(ROOT / "PROTOCOLLO.md", PLAN)
    checked(geometry / "misura.py", GEOMETRY)
    geom = runpy.run_path(str(geometry / "misura.py"))
    short = json.loads(checked(geometry / "riscontro-0.json", SHORT))

    astrometry = ROOT.parent / "BKL046-GO9433-A8-Registrazione-20261210/registra.py"
    astrometry_code = checked(astrometry, noise["ASTRO"])
    if wide:
        checked(ROOT / "PROTOCOLLO-850.md", WIDE_PLAN)
        parameter = b"(radii <= 500)"
        if astrometry_code.count(parameter) != 1:
            raise ValueError("Pinned astrometry search radius missing")
        astro = {"__name__": "pinned_astrometry", "__file__": str(astrometry)}
        exec(compile(astrometry_code.replace(parameter, b"(radii <= 850)"), str(astrometry), "exec"), astro)
    else:
        astro = runpy.run_path(str(astrometry))
    positions = ROOT.parent / "BKL046-GO9433-Scie-MAST-20261210/coordinate-0.json"
    regions = {row["ordinal"]: row for row in json.loads(checked(positions, astro["POSITIONS"]))}
    catalog_path = archive / "bkl046-ngc104-go9433-short-matches-v757/short-matches.json"
    catalog = json.loads(checked(catalog_path, astro["CONTROLS"]))["sources"]

    source = archive / "bkl046-ngc104-go9433-aperture-v762/flux-aperture.py"
    code = checked(source, noise["APERTURE"]).decode().split("\none,reg1=visit(", 1)[0]
    base = archive / "bkl046-ngc104-go9433-fits-v756"
    sys.argv = [str(source), str(base), str(catalog_path), str(output), str(runtime),
                str(archive / "bkl046-ngc104-go9433-pam-v759")]
    api = {"__name__": "pinned_aperture", "__file__": str(source)}
    exec(compile(code, str(source), "exec"), api)
    image = astro["image"]
    image.__globals__.update({name: api[name] for name in ("fits", "WCS", "np")})
    a8 = image(raw_a8, astro["A8"], 1.0, "j6mfa8v8q")
    frames, registrations = [], []
    for ordinal, (root, field, chip_field) in LONG.items():
        entry = api["manifest"][root]
        frame = image(base / entry["file"], entry["sha256"], 340.0, root)
        frames.append(frame)
        row = astro["register"](regions[ordinal], catalog, frame, a8, field, chip_field)
        if wide and row["qualified"]:
            np = api["np"]
            center = np.array(row["registeredCenterXY"])
            shift = np.array(row["translationXY"])
            local = [np.linalg.norm(control["offsetXY"] - shift) for control in row["controls"]
                     if control["catalogIndex"] % 3 == 0
                     and np.linalg.norm(control["targetXY"] - center) <= 500]
            row["localHeldOut"] = len(local)
            row["localHeldOutP90Px"] = float(np.quantile(local, .90)) if local else None
            row["qualified"] = len(local) >= 10 and row["localHeldOutP90Px"] <= .75
        registrations.append(dict(row, exposure=root, inputSha256=entry["sha256"]))

    short_registration = json.loads(checked(astrometry.parent / "riscontro-0.json", noise["REG"]))
    expected_ext, = {row["a8Extension"] for row in short_registration["rows"]
                     if row["ordinal"] in LONG and row["qualified"]}
    report = {"schema": "BKL046_GO9433_PHYSICAL_RESAMPLING_340S_V1", "protocolSha256": PLAN,
              "shortControlSha256": SHORT, "registrations": registrations,
              "scientificClosures": 0, "nativeExecutions": 0, "status": "registration-refused"}
    if wide:
        report["wideProtocolSha256"] = WIDE_PLAN
    if all(row["qualified"] and row["a8Extension"] == expected_ext for row in registrations):
        measure = noise["measure"]
        namespace = measure.__globals__
        collected = {mode: [] for mode in geom["MODES"]}
        namespace.update(np=api["np"], binary_dilation=binary_dilation,
                         original_read_mode=noise["read_mode"])
        namespace["read_mode"] = lambda first, second, keep, mode: geom["measure_shapes"](
            namespace, collected, first, second, keep, mode)
        shifts = [api["np"].array(row["translationXY"]) for row in registrations]
        rows = [measure(a8[expected_ext], frames, shifts, api["pams"], center)
                for center in short["tileCentersXY"]]
        coverage = [{key: value for key, value in row.items() if key not in geom["MODES"]} for row in rows]
        accepted = [row for row in rows if row["status"] == "diagnostic-counts"]
        report.update(status="coverage-refused", coverage=coverage, regionsAccepted=len(accepted))
        if accepted and any(tile[4, 4] for tile in collected["bilinear"]):
            report.update(status="diagnostic-counts", modes={
                mode: geom["summarize"](namespace, collected[mode], {
                    "completeBlocks": sum(len(tile[4, 4]) for tile in collected[mode])})
                for mode in geom["MODES"]})
    with output.open("x", encoding="utf-8", newline="\n") as file:
        json.dump(report, file, indent=2, sort_keys=True, allow_nan=False)
        file.write("\n")
    print(report["status"], [(row["exposure"], row.get("heldOutP90Px"), row["heldOut"])
                             for row in registrations], report.get("regionsAccepted", 0))


if __name__ == "__main__":
    main()
