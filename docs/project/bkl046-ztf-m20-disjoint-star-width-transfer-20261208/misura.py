"""Predict crowded-pair PSF width from disjoint isolated stars in the same visit."""
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys


def pinned(path, digest):
    data = path.read_bytes()
    if sha256(data).hexdigest() != digest:
        raise ValueError(f"SOURCE_PIN: {path.name}")
    return data


def hook(code, needle, replacement):
    if code.count(needle) != 1:
        raise ValueError("REPLAY_BOUNDARY")
    return code.replace(needle, replacement)


def fit_width(q, factor, cols, pixels, support, patches, relative, empirical, zp):
    np = q["np"]
    if factor == 1:
        kernel = empirical
    else:
        grid = np.arange(23) - 11
        coords = grid / factor
        first = np.stack([np.interp(coords, grid, row, left=0, right=0) for row in empirical])
        final = np.stack([np.interp(coords, grid, row, left=0, right=0) for row in first.T]).T
        kernel = final / final.sum()
    design = cols.copy()
    for col, (patch, shift) in enumerate(zip(patches, relative, strict=True)):
        try:
            weights = q["shifted_weights"](kernel, *shift)
        except ValueError as exc:
            if str(exc) != "Shifted PSF loses too much modeled flux":
                raise
            return dict(status="SUPPORT_MASS")
        layer = np.zeros(support.shape)
        layer[patch] = weights
        design[:, col] = layer[support]
    if np.linalg.matrix_rank(design) != 5:
        return dict(status="DESIGN_RANK")
    coef = np.linalg.pinv(design) @ pixels
    flux = float(coef[0])
    return dict(status="OK",width=factor,rms=float(np.sqrt(np.mean((pixels-design @ coef)**2))),
                faintMagnitude=float(zp-2.5*np.log10(flux)) if flux > 0 else None)


def transfer(source, root, isolated, observed, orion, *args):
    plan = json.loads(pinned(root / "protocollo.json", "3b47ddb97ac9534cd934a86bf582a1ed3a213e532df370adc3a2ecef0c051d9e"))
    donor_path = isolated / "verifica.py"
    donor = pinned(donor_path, plan["isolatedCode"]).decode()
    expected_donors = json.loads(pinned(isolated / "riscontro.json", plan["isolatedReport"]))
    donor_state = {}

    def record_donors(observed_models, positions, eligible):
        for (ref, ident), results in observed_models.items():
            if ident in eligible and all(results[factor]["status"] == "OK" for factor in plan["widths"]):
                donor_state.setdefault(ref, {})[ident] = (positions[ident], results)

    token = "    folds = []"
    donor = hook(donor, token, "    record_donors(observed, stars, eligible)\n" + token)
    scope = dict(__name__="donor_replay", __file__=str(donor_path), record_donors=record_donors)
    exec(compile(donor,str(donor_path),"exec"),scope)
    donor_replay = source.with_suffix(".donors.json")
    scope["main"]([str(arg) for arg in (*args, orion)], donor_replay)
    assert json.loads(donor_replay.read_bytes()) == expected_donors and len(donor_state)==10

    observed_path = observed / "verifica.py"
    observer = pinned(observed_path, plan["observedCode"]).decode()
    expected = json.loads(pinned(observed / "riscontro.json", plan["observedReport"]))
    pair_ids = {pair[key] for pair in expected["candidates"] for key in ("faint","bright")}
    assert all(not pair_ids.intersection(donors) for donors in donor_state.values())
    fits = {}

    def evaluate(q, row, visit, cols, pixels, support, x, y, centers, origin, empirical):
        np = q["np"]
        ref = visit["ref"]
        observed_xy = np.array(row["positions"])
        sky_scale = np.array([3600*np.cos(np.deg2rad(observed_xy[:,1].mean())),3600])
        candidates = []
        for ident, (position, losses) in donor_state[ref].items():
            distance = float(np.linalg.norm((observed_xy-position)*sky_scale,axis=1).min())
            if distance >= plan["minimumDistanceArcsec"]:
                candidates.append((distance,ident,losses))
        assert len(candidates) >= plan["minimumGlobal"]
        ranked = sorted(candidates)
        local = ranked[:plan["localCount"]]

        def predict(training):
            return min(plan["widths"],key=lambda w:(median(d[2][w]["relativeLoss"] for d in training),
                                                    abs(w-1),w))
        relative = np.stack([x,y],axis=-1)-centers
        patches = [np.ix_(cy-origin[1]+q["axis"],cx-origin[0]+q["axis"]) for cx,cy in centers]
        models = {name:fit_width(q,width,cols,pixels,support,patches,relative,empirical,visit["zpMag"])
                  for name,width in (("nominal",1),("global",predict(ranked)),("local",predict(local)))}
        fits[ref,row["faint"]] = dict(visit=ref, faint=row["faint"], separation=row["separation"],
                                     trainingCount=len(ranked), localDonors=[(r[1],r[0]) for r in local],
                                     models=models)

    token = "    one = np.linalg.pinv(cols[:, [0, 2, 3, 4]])"
    observer = hook(observer, token,
                    "    evaluate(q,row,visit,cols,pixels,support,x,y,centers,lo,empirical)\n" + token)
    scope = dict(__name__="pair_replay", __file__=str(observed_path), evaluate=evaluate)
    exec(compile(observer,str(observed_path),"exec"),scope)
    pair_replay = source.with_suffix(".pairs.json")
    scope["main"]([str(arg) for arg in args],pair_replay)
    assert json.loads(pair_replay.read_bytes()) == expected and len(fits)==287
    for ref, records in expected["fits"].items():
        for pair, record in zip(expected["candidates"],records,strict=True):
            if record["status"]=="OK":
                nominal=fits[ref,pair["faint"]]["models"]["nominal"]
                assert nominal["faintMagnitude"]==record["faintJointMag"]
                assert nominal["rms"]==record["stampRmsDn"][1]
    matches = []
    for row in expected["repeatability"]:
        if row["status"] != "COMPARABLE":
            continue
        a,b = (fits[(ref,row["faint"])]["models"] for ref in row["visits"])
        changes = {}
        for name in a:
            if all(model["status"]=="OK" and model["faintMagnitude"] is not None
                   for model in (a[name],b[name])):
                changes[name] = b[name]["faintMagnitude"]-a[name]["faintMagnitude"]
        assert changes["nominal"] == row["jointDelta"]
        matches.append(dict(faint=row["faint"],visits=row["visits"],deltas=changes))
    full = [row for row in fits.values() if all(model["status"]=="OK" for model in row["models"].values())]
    full_matches = [row for row in matches if len(row["deltas"])==3]
    per_pair = defaultdict(list)
    for row in full_matches:
        per_pair[row["faint"]].append(row["deltas"])
    stats = {}
    for name in ("global","local"):
        stats[name] = dict(widthCounts=dict(Counter(row["models"][name]["width"] for row in full)),
                           rmsImproved=sum(row["models"][name]["rms"]<row["models"]["nominal"]["rms"] for row in full),
                           medianRelativeRms=median(row["models"][name]["rms"]/row["models"]["nominal"]["rms"]-1 for row in full),
                           repeatImproved=sum(abs(row["deltas"][name])<abs(row["deltas"]["nominal"]) for row in full_matches),
                           repeatImprovedPerPair=sum(median(abs(d[name]) for d in rows)<
                                                     median(abs(d["nominal"]) for d in rows) for rows in per_pair.values()))
    report = dict(schema="BKL046_ZTF_M20_COMPANION_LOCAL_ISOLATED_WIDTH_TRANSFER_V1",
                  baselineReplaysExact=True, donorAndTargetIdsDisjoint=True,
                  protocolSha256="3b47ddb97ac9534cd934a86bf582a1ed3a213e532df370adc3a2ecef0c051d9e", nativeExecutions=0, scientificClosures=0,
                  observedStamps=len(fits), commonStamps=len(full), originalRepeatMatches=len(matches),
                  commonRepeatMatches=len(full_matches), commonPairIds=len(per_pair),
                  localBeatsGlobalRms=sum(row["models"]["local"]["rms"]<row["models"]["global"]["rms"] for row in full),
                  localBeatsGlobalRepeat=sum(abs(row["deltas"]["local"])<abs(row["deltas"]["global"]) for row in full_matches),
                  summary=stats, stamps=list(fits.values()), repeatability=matches)
    with source.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(report,out,sort_keys=True,indent=2,allow_nan=False)
        out.write("\n")


if __name__=="__main__":
    transfer(Path(sys.argv[-1]),Path(__file__).parent,*(Path(arg) for arg in sys.argv[1:-1]))