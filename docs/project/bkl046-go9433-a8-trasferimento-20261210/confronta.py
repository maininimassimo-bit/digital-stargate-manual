"""Compare matched, held-out unsaturated stars between A8 and both short visits."""

from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys


ROOT = Path(__file__).resolve().parent
PLAN = "a546559d87a2a40fad4077e010596527260f4f1462de8030bb5ddcc90d354f5a"
REG = "85267f3b793ac67c35330e8ff115cd30f94c4e4edd83692c985179ccd5560306"
PHOTO = "d968a1118948cf8e0f28965f0c579ed6ccecd3c687a81cf05616887f39e2e375"
ASTRO = "763d3f0ed03332598d864f63ad3caf28a154f77652a0c16ce39b995368d516ad"
APERTURE = "823b4d65f2495b30b55ada5a48bc2f5e86de023abc869ac6be0f6a5d9e5e5783"


def checked(path, expected):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != expected:
        raise ValueError(f"Bad pin for {path.name}")
    return raw


def photometry(frame, center, api):
    if center is None:
        return {"status": "no-centroid"}
    sci, dq, err, _, chip = frame
    a, d, e, p = [api["stamp"](plane, center) for plane in (sci, dq, err, api["pams"][chip])]
    if a is None:
        return {"status": "edge"}
    mask = api["disk"]
    sky = api["sky"](a, d)
    if sky is None or np.any(d[mask]) or not np.isfinite(a[mask]).all():
        return {"status": "dq-or-background"}
    flux = float(np.sum((a[mask].astype(float)-sky) * p[mask]))
    if flux <= 0:
        return {"status": "nonpositive-flux"}
    try:
        sigma, _, _ = api["conditional_sigma"](a, d, e, p, mask)
        neighbours = api["local_neighbours"](a, d, e, mask, sky)
    except ValueError:
        return {"status": "uncertainty-or-core"}
    if flux < 20*sigma:
        return {"status": "low-snr"}
    if any(row["relativeCoreFlux"] >= .05 for row in neighbours):
        return {"status": "contaminated"}
    return {"status": "measured", "electrons": flux, "conditionalSigmaElectrons": sigma}


def summary(rows):
    accepted = sorted((row for row in rows if "ratio" in row), key=lambda row: row["a8"]["electrons"])
    result = {"total": len(rows), "accepted": len(accepted)}
    if not accepted:
        return result
    ratios = [row["ratio"] for row in accepted]
    middle = len(ratios)//2
    return {**result, "ratioQuantiles16_50_84": np.quantile(ratios,[.16,.5,.84]).tolist(),
            "faintMedianRatio": float(np.median(ratios[:middle])) if middle else None,
            "brightMedianRatio": float(np.median(ratios[middle:])),
            "a8ElectronsRange": [accepted[0]["a8"]["electrons"], accepted[-1]["a8"]["electrons"]]}


if __name__ == "__main__":
    archive, raw_a8, runtime, output = map(Path, sys.argv[1:])
    checked(ROOT / "PROTOCOLLO.md", PLAN)
    astrometry = ROOT.parent / "BKL046-GO9433-A8-Registrazione-20261210"
    previous = ROOT.parent / "BKL046-GO9433-A8-Fotometria-20261210"
    regions = json.loads(checked(astrometry / "riscontro-0.json", REG))["rows"]
    targets = json.loads(checked(previous / "riscontro-0.json", PHOTO))["rows"]
    pinned = astrometry / "registra.py"
    checked(pinned, ASTRO)
    astro = runpy.run_path(str(pinned))
    source = archive / "bkl046-ngc104-go9433-aperture-v762/flux-aperture.py"
    code = checked(source, APERTURE).decode().split("\none,reg1=visit(", 1)[0]
    sys.argv = [str(source), str(archive / "bkl046-ngc104-go9433-fits-v756"),
                str(archive / "bkl046-ngc104-go9433-short-matches-v757/short-matches.json"),
                str(output), str(runtime), str(archive / "bkl046-ngc104-go9433-pam-v759")]
    api = {"__name__": "pinned_aperture", "__file__": str(source)}
    exec(compile(code, str(source), "exec"), api)
    np = api["np"]
    load = astro["image"]
    load.__globals__.update({name: api[name] for name in ("fits", "WCS", "np")})
    a8 = load(raw_a8, astro["A8"], 1.0, "j6mfa8v8q")
    all_rows = []
    visits = {}
    for visit, (exposure, field, chip_field) in astro["VISITS"].items():
        known = api["manifest"][exposure]
        short = load(Path(sys.argv[1])/known["file"], known["sha256"], 10.0, exposure)
        results = {}
        for region in regions:
            if region["visit"] != visit or not region["qualified"]:
                continue
            frame = a8[region["a8Extension"]]
            for star in region["controls"]:
                idx = star["catalogIndex"]
                if idx % 3 or idx in results:
                    continue
                member = api["pairs"]["sources"][idx]
                frame10 = short[member[chip_field]]
                xy10 = astro["centroid"](frame10, member[field])
                m1 = photometry(frame, star["targetXY"], api)
                m10 = photometry(frame10, xy10, api)
                row = {"visit": visit, "catalogIndex": idx, "a8": m1, "tenSeconds": m10}
                if m1["status"] == m10["status"] == "measured":
                    f1, f10 = m1["electrons"], m10["electrons"]
                    ratio = f10/(10*f1)
                    row.update(ratio=ratio, conditionalRatioSigma=float(
                        ratio*np.hypot(m1["conditionalSigmaElectrons"]/f1, m10["conditionalSigmaElectrons"]/f10)))
                results[idx] = row
        rows = list(results.values())
        visits[visit] = summary(rows)
        all_rows.extend(rows)
    overall = summary(all_rows)
    max_flux = overall.get("a8ElectronsRange", [None,None])[1]
    support = {str(row["ordinal"]): row["apertures"]["5"]["electrons"]/max_flux for row in targets} if max_flux else {}
    report = {"schema": "BKL046_GO9433_A8_TEN_SECOND_TRANSFER_V1", "protocolSha256": PLAN,
              "byVisit": visits, "pooled": overall, "controls": all_rows, "targetsToBrightestControl": support,
              "transferTo340SecondsVerified": False, "nativeExecutions": 0, "scientificClosures": 0}
    with output.open("x", encoding="utf-8", newline="\n") as file:
        json.dump(report, file, sort_keys=True, indent=2, allow_nan=False)
        file.write("\n")
    print(json.dumps({"byVisit": visits, "pooled": overall, "targetsToBrightestControl": support}))
