"""Measure the contribution of spatial terms beyond a common zero-sum offset."""
from hashlib import sha256
import json
from pathlib import Path
import sys
import tempfile


def pinned(path, digest):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError(f"Hash mismatch: {path.name}")
    return raw


def constant_control(np, sector, incidence, constraints, contrasts, visits, loss, create):
    operator = incidence @ constraints

    def offsets(data):
        result = np.empty_like(visits)
        for k in range(4):
            test = sector == k
            mean = np.mean(data[:, ~test], axis=1)
            beta, _, rank, _ = np.linalg.lstsq(operator, mean, rcond=None)
            if rank != 3:
                raise ValueError("Constant design lost rank")
            result[:, test] = (constraints @ beta)[:, None]
        np.testing.assert_allclose(result.sum(axis=0), 0, atol=1e-10, rtol=0)
        return result

    base = offsets(contrasts)
    spectrum = loss(contrasts - incidence @ base)
    synthetic = []
    for peak in (1, 2):
        metrics = []
        for label, aperture, host, vertex, edge in create(peak):
            before = (vertex - visits)[:, aperture].sum(axis=1)
            after = ((vertex - offsets(edge)) - (visits - base))[:, aperture].sum(axis=1)
            np.testing.assert_allclose(before.sum(), after.sum(), atol=1e-9, rtol=0)
            if before[host] <= 0:
                raise ValueError("Degenerate injection aperture")
            response = after / before[host]
            ret = float(response[host])
            leak = float(np.max(np.abs(np.delete(response, host))))
            metrics.append(dict(position=label, visit=host, retention=ret, leakage=leak, passes=ret >= .9 and leak <= .05))
        if len(metrics) != 8:
            raise ValueError("Incomplete injection matrix")
        synthetic.append(dict(peakDn=peak, minimumRetention=min(x["retention"] for x in metrics),
                              maximumLeakage=max(x["leakage"] for x in metrics), tests=metrics))
    return dict(p90Dn=spectrum, synthetic=synthetic)


def instrument(source):
    start = source.index("\n    for peak in plan[")
    end = source.index("\n\nif __name__", start)
    return source[:start] + """
    def create(peak):
        for label, pos in positions:
            aperture = apertures[label]
            signal = [peak * np.exp(-.5 * ellipse(x, y, pos)) for x, y, _ in cells]
            for host in range(4):
                vertex, edge = measure(signal, np.eye(4)[host])
                yield label, aperture, host, vertex, edge

    trial = constant_control(np, sector, incidence, constraints, contrasts, visit,
                             lambda residual: loss(residual).tolist(), create)
    report_to(output, dict(report, supportQualified=True, arms=arms, constant=trial,
                           uncorrectedP90Dn=loss(contrasts).tolist()))
""" + source[end:]


def output_m20(env):
    np = env["np"]
    pred = env["env"]
    original = env["original"]
    regions = env["regions"]

    def measure(peak):
        for label, centre in pred["injections"].items():
            aperture = pred["ellipse"](*env["centres"].T, centre) <= 4
            profile = [peak * np.exp(-.5 * pred["ellipse"](r["x"], r["y"], centre)) for r in regions]
            for host in range(4):
                members = np.eye(4)[host]
                values = [x + members[:, None] * y for x, y in zip(original, profile, strict=True)]
                vertex, edge = env["measure"](values)
                yield label, aperture, host, vertex, edge

    visit, contrasts = env["measure"](original)

    def loss(residual):
        return [pred["loss"](r) for r in residual]

    return constant_control(np, env["sector"], env["incidence"], env["constraint"], contrasts, visit, loss, measure), loss(contrasts)


def main(h, archive, transfer, cygnus_correlation, wide, masks, prediction, orion, cygnus, joint, robust,
         comparison, runtime, output):
    root = Path(__file__).parent
    authority = "5f5bb41d588a4cfe7e4810398fa400e61b0ede39cb68c6cde53ae0156b3d9d1a"
    plan = json.loads(pinned(root / "protocollo.json", authority))
    comparison_source = pinned(comparison / "misura.py", plan["comparisonEngine"]).decode()
    baselines = json.loads(pinned(comparison / "riscontro.json", plan["comparisonReceipt"]))
    base = {row["field"]: row for row in baselines["fields"]}
    helper = {"__file__": str(comparison / "misura.py"), "__name__": "comparison_pins"}
    exec(compile(comparison_source, helper["__file__"], "exec"), helper)
    original_protocol_path = comparison / "protocollo.json"
    original_protocol_pin = comparison_source.split('    authority = "', 1)[1].split('"', 1)[0]
    pins = json.loads(pinned(original_protocol_path, original_protocol_pin))["sourcePins"]
    orion_code = pinned(orion / "misura.py", pins["orionEngine"]).decode()
    cygnus_code = pinned(cygnus / "misura.py", pins["cygnusEngine"]).decode()
    marker = '    engine = {"__file__": __file__, "__name__": "cygnus_differential"}'
    cygnus_code = helper["once"](cygnus_code, marker,
                                  '    source = instrument(source)\n' + marker[:-1] + ', "constant_control": constant_control}')
    loaders = []
    for script, source in ((orion / "misura.py", instrument(orion_code)), (cygnus / "misura.py", cygnus_code)):
        env = dict(__file__=str(script), __name__="ablation_input", instrument=instrument, constant_control=constant_control)
        exec(compile(source, str(script), "exec"), env)
        loaders.append(env["main"])
    temps = Path(tempfile.gettempdir()).resolve(strict=True)
    with tempfile.TemporaryDirectory(prefix="bkl046-ztf-constant-", dir=temps) as tmp:
        scratch = Path(tmp).resolve(strict=True)
        if scratch.parent != temps or not scratch.name.startswith("bkl046-ztf-constant-"):
            raise ValueError("Temporary output root differs")
        fr, sr = scratch / "orion.json", scratch / "cygnus.json"
        loaders[0](h / "BKL046-MARS-ZTF-notti-indipendenti-20261206", robust, runtime, fr)
        loaders[1](archive, orion, robust, runtime, sr)
        fields = {}
        for name, result in (("Orion", fr), ("Cygnus", sr)):
            record = json.loads(result.read_bytes())
            prior = base[name]
            if record["uncorrectedP90Dn"] != prior["uncorrectedP90Dn"] or record["strictCells"] != prior["cells"]:
                raise ValueError(f"Older uncorrected cohort differs: {name}")
            if [r["p90Dn"] for r in record["arms"]] != [r["p90Dn"] for r in prior["arms"]]:
                raise ValueError(f"Older model matrices differ: {name}")
            fields[name] = record["constant"]

    driver = joint / "misura.py"
    source = pinned(driver, plan["m20JointEngine"]).decode()
    env = {"__file__": str(driver), "__name__": "m20_ablation"}
    args = sys.argv
    try:
        sys.argv = [str(driver), *map(str, (h, transfer, cygnus_correlation, wide, masks, prediction, runtime, output))]
        exec(compile(source[:source.index("\nvisit,contrasts = ")], str(driver), "exec"), env)
    finally:
        sys.argv = args
    fields["M20"], raw = output_m20(env)
    if raw != base["M20"]["uncorrectedP90Dn"]:
        raise ValueError("M20 uncorrected P90 did not reproduce")

    results = []
    ratios = helper["ratios"]
    for name, trial in fields.items():
        prior = base[name]
        ref = trial["p90Dn"]
        results.append(dict(field=name, cells=prior["cells"], constant=trial,
                            constantVersusUncorrected=ratios(ref, prior["uncorrectedP90Dn"]),
                            affineVersusConstant=[dict(multiplier=arm["multiplier"], **ratios(arm["p90Dn"], ref))
                                                  for arm in prior["arms"]]))
    summary = dict(schema=plan["schema"], protocolSha256=authority, fields=results, nativeExecutions=0, scientificClosures=0)
    with output.open("x", encoding="utf-8", newline="\n") as writer:
        json.dump(summary, writer, sort_keys=True, indent=2, allow_nan=False)
        writer.write("\n")


if __name__ == "__main__":
    main(*(Path(x) for x in sys.argv[1:]))
