"""Compare spatial predictions on complete held M20 annulus sectors."""
from hashlib import sha256
import json
from pathlib import Path
import sys

KEYS = ("darkEarlier", "darkLater", "bright")
KINDS = ("sciimg", "mskimg")
PLAN = "65c4331270409f4841f50fc81c706642d7e877e27a16f830ad715089eb13846d"


def require(condition, label):
    if not condition:
        raise ValueError(label)


def pinned(path, expected):
    raw = path.read_bytes()
    require(sha256(raw).hexdigest() == expected, str(path))
    return raw


def grid(scope, config):
    np, u, skycoord = (scope[name] for name in ("np", "u", "SkyCoord"))
    inner, outer = config["radiiArcsec"]
    extent = np.arange(-outer, outer + 1, config["gridArcsec"])
    east, north = (a.ravel() for a in np.meshgrid(extent, extent))
    annulus = (np.hypot(east, north) >= inner) & (np.hypot(east, north) <= outer)
    east, north = east[annulus], north[annulus]
    origin = skycoord(*config["target"], unit="deg", frame="icrs")
    sky = skycoord(east * u.arcsec, north * u.arcsec,
                   frame=origin.skyoffset_frame()).transform_to("icrs")
    return east, north, sky


def visit_vectors(root, entry, scope, sky):
    plan = json.loads(pinned(root / "piano.json", entry["plan"]))
    rows = json.loads(pinned(root / "acquisizione.json", entry["index"]))
    require(len(plan["membership"]) == 1, "triplet scope")
    membership = plan["membership"][0]
    index = {(row["ref"], row["kind"]): row for row in rows}
    require(len(rows) == len(index) == 6 and
            set(index) == {(membership[key]["ref"], kind) for key in KEYS for kind in KINDS},
            "product roster")
    if entry["recovery"]:
        row = json.loads(pinned(root / "recupero.json", entry["recovery"]))
        key = (row["ref"], row["kind"])
        require(key in index and not index[key].get("sha256") and row["sha256"], "recovery")
        index[key] = row
    values = []
    for key in KEYS:
        visit = membership[key]
        ref = visit["ref"]
        frames = []
        for kind in KINDS:
            row = index[ref, kind]
            name = f"ztf_{ref}_000282_zr_c11_o_q2_{kind}.fits"
            require(name == row["file"], "image identity")
            frames.append(scope["read_image"](root / "fits" / name, row["sha256"]))
        header = frames[0][1]
        require(header["INFOBITS"] == 0 and abs(header["OBSJD"] - visit["jd"]) < 1e-6 and
                header["EXPTIME"] == 30, "visit header")
        values.append(scope["sample"](*frames, sky)[0])
    alpha = 0.5
    if entry["darkWeight"] == "time-interpolated":
        earlier, later, bright = (membership[key]["jd"] for key in KEYS)
        require(earlier < bright < later, "bright visit bracket")
        alpha = (bright - earlier) / (later - earlier)
    return values, alpha


def report_folds(np, matrix, x, y, signal, minimum):
    results = {}
    for label, region in (
        ("NE", (x >= 0) & (y >= 0)), ("NW", (x < 0) & (y >= 0)),
        ("SE", (x >= 0) & (y < 0)), ("SW", (x < 0) & (y < 0)),
    ):
        require(int(region.sum()) >= minimum, "held quadrant support")
        train, test = ~region, region
        beta, _, rank, _ = np.linalg.lstsq(matrix[train], signal[train], rcond=None)
        require(rank == 3, "train matrix rank")
        residuals = {
            "constant": signal[test] - signal[train].mean(),
            "plane": signal[test] - matrix[test] @ beta,
        }
        results[label] = dict(heldPoints=int(test.sum()), medianDn=float(np.median(signal[test])),
                              dnPer100ArcsecEast=float(beta[1]), dnPer100ArcsecNorth=float(beta[2]),
                              models={name: dict(medianResidualDn=float(np.median(delta)),
                                                 medianAbsoluteResidualDn=float(np.median(abs(delta))))
                                      for name, delta in residuals.items()})
    return dict(medianDn=float(np.median(signal)), folds=results, planeImprovedSectors=sum(
        v["models"]["plane"]["medianAbsoluteResidualDn"] <
        v["models"]["constant"]["medianAbsoluteResidualDn"] for v in results.values()))


def main(root, output):
    spec = json.loads(pinned(root / "protocollo.json", PLAN))
    scope = {"__name__": "frozen_m20_sampler"}
    sampler = root / "sampler" / "misura.py"
    exec(compile(pinned(sampler, spec["samplerSha256"]), str(sampler), "exec"), scope)
    config = json.loads(pinned(root / "sampler" / "protocollo.json", spec["samplerConfigSha256"]))
    np = scope["np"]
    x, y, sky = grid(scope, config)
    visits = {}
    for entry in spec["triplets"]:
        vectors, alpha = visit_vectors(root / entry["source"], entry, scope, sky)
        common = np.isfinite(vectors).all(axis=0)
        require(int(common.sum()) >= config["minimumSamples"] and
                common.mean() >= config["minimumCommonFraction"], "common support")
        earlier, later, bright = (values[common].astype(float) for values in vectors)
        xx, yy = x[common], y[common]
        matrix = np.column_stack((np.ones(int(common.sum())), xx / 100, yy / 100))
        metrics = {}
        for name, signal in {
            "brightMinusDark": bright - ((1 - alpha) * earlier + alpha * later),
            "laterMinusEarlierDark": later - earlier,
        }.items():
            metrics[name] = report_folds(np, matrix, xx, yy, signal, spec["minimumHeldSamples"])
        visits[entry["year"]] = dict(commonPoints=int(common.sum()), laterDarkWeight=alpha, metrics=metrics)
    report = dict(schema="BKL046_M20_HELD_TRIPLET_SPATIAL_RESULT_V1", protocolSha256=PLAN,
                  years=visits, nativeExecutions=0, scientificClosures=0)
    with output.open("x", encoding="utf-8", newline="\n") as file:
        json.dump(report, file, sort_keys=True, indent=2, allow_nan=False)
        file.write("\n")


if __name__ == "__main__":
    main(*(Path(x).resolve() for x in sys.argv[1:]))
