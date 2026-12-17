"""Vary only Orion support and transfer the archived M20 geometry."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from textwrap import indent


def pinned(path, digest):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError(f"Hash mismatch: {path.name}")
    return raw


def run_m20(plan, prediction, inputs, runtime, output):
    path = prediction / "misura.py"
    source = pinned(path, plan["m20Source"]).decode("utf-8")
    report = json.loads(pinned(prediction / "riscontro.json", plan["m20Result"]))
    env = {"__file__": str(path), "__name__": "m20_geometry"}
    args = sys.argv
    try:
        sys.argv = [str(path), *map(str, (*inputs, runtime, output))]
        exec(compile(source[:source.index("\ndef measurements(")], str(path), "exec"), env)
    finally:
        sys.argv = args
    if len(env["centres"]) != report["cells"] or env["counts"] != plan["fixedSectorCounts"]:
        raise ValueError("M20 geometry did not reproduce")
    return env


def run_orion(plan, path, archive, robust, runtime, output, experiment):
    driver = path / "misura.py"
    source = pinned(driver, plan["orionSource"]).decode("utf-8")
    prefix, fit = source.split("\n    incidence = ", 1)
    prefix = prefix.replace("def main(archive, robust, runtime, output):",
                            "def main(archive, robust, runtime, output, experiment):")
    fit, final = ("\n    incidence = " + fit).split("\n    report_to(output, dict(report, supportQualified=True", 1)
    if "commonSkyVerified=True, fitExecuted=True, arms=arms" not in final:
        raise ValueError("Unexpected Orion report boundary")
    source = prefix + "\n    def fit(cells, sector, xy, apertures):" + indent(fit, "    ")
    source += "\n        return arms\n    plan.update(peaksDn=experiment_peaks, arms=experiment_arms)\n    experiment(np, report, cells, centres, anchor, xy, sector, apertures, fit)\n"
    env = {"__file__": str(driver), "__name__": "orion_geometry",
           "experiment_peaks": plan["peaksDn"], "experiment_arms": plan["arms"]}
    exec(compile(source, str(driver), "exec"), env)
    env["main"](archive, robust, runtime, output, experiment)


def main(h, transfer, cygnus, wide, masks, prediction, orion, robust, runtime, output):
    root = Path(__file__).parent
    authority = "65f39a13b35642bd02f29f692e6a051a45de87adca13bae034fdae4b71963510"
    plan = json.loads(pinned(root / "protocollo.json", authority))
    prior = json.loads(pinned(orion / "riscontro.json", plan["orionResult"]))
    m20 = run_m20(plan, prediction, (h, transfer, cygnus, wide, masks), runtime, output)

    def experiment(np, report, cells, centres, anchor, xy, sector, apertures, fit):
        if report["strictCells"] != prior["strictCells"] or report["strictSectorCounts"] != prior["strictSectorCounts"]:
            raise ValueError("Full Orion geometry did not reproduce")
        xy_orion = np.asarray(centres) - anchor
        mcentre = np.median(m20["centres"], axis=0)
        xy_m20 = m20["centres"] - mcentre
        m20_apertures = [m20["ellipse"](*m20["centres"].T, pos) <= 4 for pos in m20["injections"].values()]
        mclasses = m20_apertures[0].astype(int) + 2 * m20_apertures[1].astype(int)
        oclasses = apertures["centre"].astype(int) + 2 * apertures["offset"].astype(int)
        used, chosen, distances = set(), [], []
        for target, quad, cls in zip(xy_m20, m20["sector"], mclasses, strict=True):
            candidates = [i for i in np.flatnonzero((sector == quad) & (oclasses == cls)) if i not in used]
            if not candidates:
                raise ValueError("No compatible Orion footprint cell")
            distances_squared = np.sum((xy_orion[candidates] - target) ** 2, axis=1)
            best = int(np.argmin(distances_squared))
            selected = int(candidates[best])
            chosen.append(selected)
            used.add(selected)
            distances.append(float(np.sqrt(distances_squared[best])))
        cohorts = [("footprint", np.array(chosen), distances)]
        for seed in plan["dispersedSeeds"]:
            rng = np.random.default_rng(seed)
            for _ in range(100):
                indices = np.sort(np.concatenate([rng.choice(np.flatnonzero(sector == i), n, replace=False)
                                                 for i, n in enumerate(plan["fixedSectorCounts"])]))
                if min(np.count_nonzero(mask[indices]) for mask in apertures.values()) >= 6:
                    cohorts.append((f"dispersed-{seed}", indices, None))
                    break
            else:
                raise ValueError("No dispersed draw met aperture support")
        output_rows = []
        for name, indices, mismatch in cohorts:
            counts = np.bincount(sector[indices], minlength=4).tolist()
            if counts != plan["fixedSectorCounts"] or len(set(indices.tolist())) != len(indices):
                raise ValueError("Matched support changed")
            aperture = {label: mask[indices] for label, mask in apertures.items()}
            selected_counts = [int(mask.sum()) for mask in aperture.values()]
            if mismatch is not None and selected_counts != [int(mask.sum()) for mask in m20_apertures]:
                raise ValueError("Matched aperture membership changed")
            arms = fit([cells[i] for i in indices], sector[indices], xy[:, indices], aperture)
            output_rows.append(dict(cohort=name, cells=len(indices), sectorCounts=counts, apertureCells=selected_counts,
                                    relativeFootprintRmsPx=None if mismatch is None else float(np.sqrt(np.mean(np.square(mismatch)))),
                                    relativeFootprintMaxPx=None if mismatch is None else max(mismatch),
                                    cellCentresRelativeToAnchor=xy_orion[indices].tolist(), arms=arms))
        with output.open("x", encoding="utf-8", newline="\n") as writer:
            json.dump(dict(schema=plan["schema"], protocolSha256=authority, fullOrionCells=len(cells),
                           cohorts=output_rows, nativeExecutions=0, scientificClosures=0),
                      writer, sort_keys=True, indent=2, allow_nan=False)
            writer.write("\n")

    run_orion(plan, orion, h / "BKL046-MARS-ZTF-notti-indipendenti-20261206", robust, runtime, output, experiment)
    result = json.loads(output.read_bytes())
    if result["schema"] != plan["schema"] or len(result["cohorts"]) != 4:
        raise ValueError("Expected matched support report absent")


if __name__ == "__main__":
    main(*(Path(x) for x in sys.argv[1:]))
