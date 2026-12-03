from hashlib import sha256
import json
from pathlib import Path
import sys


def main():
    out, runtime, support, archive = map(Path, sys.argv[1:])
    prior = archive / "BKL046-30Dor-DeMCELS-formula-continuo-20261203"
    loader = prior / "verifica.py"
    source = loader.read_bytes()
    if sha256(source).hexdigest() != "5d636a3c4671c44af4a330748b814ed58e1c6965ce953774dff67239001400a5":
        raise ValueError("Frozen DeMCELS loader changed")
    old_report = (prior / "riscontro.json").read_bytes()
    if sha256(old_report).hexdigest() != "4aaedaa2044fd2b2aa32ae3a1a8ed4e31c0bf52caf213cf5afc38f3a032dda81":
        raise ValueError("Frozen report changed")
    head, found, _ = source.decode().partition("    rows=[]")
    if not found:
        raise ValueError("Cannot locate the verified data-loader boundary")
    namespace = {"__file__": str(loader)}
    args = sys.argv
    try:
        sys.argv = [str(loader), str(prior), str(runtime), str(support), str(archive)]
        exec(compile(head + "    return locals()\n", str(loader), "exec"), namespace)
        inputs = namespace["main"]()
    finally:
        sys.argv = args
    if sha256(inputs["acquisition"]).hexdigest() != "64a850d09288c59f6b28e49d694583b07ac53866df92a784692fd065720098a5":
        raise ValueError("Frozen N673 asset manifest changed")

    np = inputs["np"]
    rad, clear, flags = (inputs[name] for name in ("rad", "clear", "flags"))
    tiles, pc_names, raw, obs, sulfur = (
        inputs[name] for name in ("tiles", "pc_names", "raw_maps", "obs", "sulfur")
    )
    resolution = inputs["loaded"]["loaded"]["state"]["resolution"]
    x, y = (resolution[name].ravel() for name in ("xx", "yy"))
    quadrant = (x >= 0).astype(int) + 2 * (y >= 0).astype(int)
    baseline = json.loads(old_report)["rows"]
    if len(baseline) != 44 or any(not row["sameSupport"] or not row["passes"] for row in baseline):
        raise ValueError("Unexpected baseline cohort")

    results = []
    distinct_masks = set()
    for case in baseline:
        a, c = case["pair"]
        valid = clear & (flags[a] | flags[c])
        bands = [obs[name] for name in (*pc_names, *tiles, *case["wfc3"])]
        valid &= np.logical_and.reduce([np.isfinite(v) for v in (*bands, *raw.values(), *sulfur.values())])
        aperture, annulus = rad <= case["radius"], (rad >= 6) & (rad <= 8)
        on, off = aperture & valid, annulus & valid
        if [on.sum() / aperture.sum(), off.sum() / annulus.sum()] != case["support"]:
            raise ValueError("Common mask differs from baseline")
        key = sha256(np.packbits(on).tobytes() + np.packbits(off).tobytes()).hexdigest()
        distinct_masks.add(key)
        for tile in tiles:
            ha, r = raw[tile, "N662"], raw[tile, "r"]
            models = {"public": obs[tile], "raw": ha, "rUnit": ha - r}
            for mode in ("N673.t060", "N673.t400"):
                models[mode] = ha - (1480*r - 160*ha - 100*sulfur[tile, mode]) / 1220
            control = {"public": case["results"][tile]["published"],
                       "raw": case["results"][tile]["models"]["rawN662"]}
            control.update({mode: case["results"][tile]["models"][mode]
                            for mode in ("rUnit", "N673.t060", "N673.t400")})
            for name, image in models.items():
                score = np.mean(image[on]) - np.median(image[off])
                if not np.isclose(score, control[name], rtol=0, atol=1e-10):
                    raise ValueError("Reference contrast differs")
            for excluded in range(4):
                keep = quadrant != excluded
                for region, selected_on, selected_off in (
                    ("aperture", on & keep, off),
                    ("annulus", on, off & keep),
                    ("both", on & keep, off & keep),
                ):
                    if min(selected_on.sum(), selected_off.sum()) < 8:
                        raise ValueError("Insufficient common support after deletion")
                    contrast = {name: float(np.mean(image[selected_on]) - np.median(image[selected_off]))
                                for name, image in models.items()}
                    results.append(dict(tile=tile, pair=case["pair"], radius=case["radius"],
                                        wfc3=case["wfc3"], mask=key, quadrant=excluded, region=region,
                                        points=[int(selected_on.sum()), int(selected_off.sum())],
                                        contrast=contrast))

    summary = {}
    for tile in tiles:
        summary[tile] = {}
        for region in ("aperture", "annulus", "both"):
            group = [row for row in results if row["tile"] == tile and row["region"] == region]
            models = {}
            public = np.array([row["contrast"]["public"] for row in group])
            for name in ("raw", "rUnit", "N673.t060", "N673.t400"):
                values = np.array([row["contrast"][name] for row in group])
                models[name] = dict(signMatches=int((np.sign(public) == np.sign(values)).sum()),
                                    negativeCount=int((values < 0).sum()),
                                    medianAbsError=float(np.median(np.abs(public-values))),
                                    maxAbsError=float(np.max(np.abs(public-values))),
                                    contrastRange=[float(values.min()), float(values.max())])
            summary[tile][region] = dict(count=len(group), publicNegative=int((public < 0).sum()),
                                         publicRange=[float(public.min()), float(public.max())], models=models)
    data = dict(schema="BKL046_30DOR_DEMCELS_SPATIAL_DELETE_ONE_V1",
                cohortSize=len(baseline), distinctCommonMasks=len(distinct_masks),
                frozenReportSha256=sha256(old_report).hexdigest(),
                purpose="Sensitivity to deleting a fixed sky quadrant; shared image pixels and no confidence intervals",
                nativeExecutions=0, summary=summary, rows=results)
    with (out / "riscontro.json").open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(data, stream, indent=2, allow_nan=False)
        stream.write("\n")
    print(json.dumps({"distinctCommonMasks": len(distinct_masks), "summary": summary}))


if __name__ == "__main__":
    main()

