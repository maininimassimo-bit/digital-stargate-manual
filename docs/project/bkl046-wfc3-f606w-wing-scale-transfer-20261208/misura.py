"""Fit an integrated-wing scale on one field and evaluate on the other field."""
from hashlib import sha256
import json
from math import exp, isclose, log, sqrt
from pathlib import Path
from statistics import median
import sys

CODE_47 = "c7b2b43c3edfc73091a7e2d9e65931886005b2ba1896cd262535d7f86278e52a"
CODE_LMC = "014f6836947a432710a95b927b4b417fa2d0a83e3b15cafb00a693121f7facf1"
PLAN_47 = "f921b532a2ac2303e19bfbcf42d23ec69b3169376b25b4d471a57ccafc26fb7c"
PLAN_LMC = "5e1dd99d551dfd6357272b2d2417bd34b65f2f3341c3b7d48ada507079745f5f"
REPORT_47 = "e31700a0e997bbeBD404723979f6a7c0642b61c2ad3ac2077bd64170b27609a6".lower()
HOOK = "                d=pred[wing]-obs[wing]"


def require(condition, detail):
    if not condition:
        raise ValueError(detail)


def digest(data):
    return sha256(data).hexdigest()


def exact(path, sha):
    raw = path.read_bytes()
    require(digest(raw) == sha, path.name)
    return raw


def once(source, old, new):
    require(source.count(old) == 1, "Capture insertion")
    return source.replace(old, new)


def inject(source, exposure):
    return once(source, HOOK, HOOK + f"\n                retain({exposure}, chip, (px,py), name, "
                "np, obs[wing], pred[wing])")


def run(program, arguments, symbols):
    previous = sys.argv
    try:
        sys.argv = [str(program), *(str(value) for value in arguments)]
        exec(compile(symbols.pop("source"), str(program), "exec"), symbols)
    finally:
        sys.argv = previous


def measure(volume, archive, runtime, work):
    work.mkdir()
    target = {}
    first = volume / "BKL046-WFC3-47Tuc-F606W-PSF-ali-v1"
    second = volume / "BKL046-WFC3-LMC-F606W-PSF-v1"
    ee = volume / "BKL046-WFC3-EE-ammassi-v1"
    prior = archive / "BKL046-WFC3-P330E-F606W-trasferimento-v1.zip"

    def retain(exposure, chip, peak, name, np, observed, predicted):
        key = exposure, chip, tuple(peak), name
        require(key not in target, ("Repeated source", key))
        target[key] = dict(observed=float(observed.sum()), predicted=float(predicted.sum()),
                           oo=float(np.dot(observed, observed)), pp=float(np.dot(predicted, predicted)),
                           op=float(np.dot(observed, predicted)))

    pristine = exact(first / "riscontro-1.json", REPORT_47)
    exact(first / "protocollo.json", PLAN_47)
    exact(second / "protocollo.json", PLAN_LMC)
    generated = work / "47tuc.json"
    code = inject(exact(first / "misura.py", CODE_47).decode(), repr("iaby01kjq"))
    run(first / "misura.py", [first / "protocollo.json", ee, prior, runtime, generated],
        dict(source=code, retain=retain))
    require(generated.read_bytes() == pristine, "47 Tuc historical replay")

    mark = 'code = compile(initial, "lmc_f606w_pinned_wing_comparison.py", "exec")'
    code = once(exact(second / "misura.py", CODE_LMC).decode(), mark,
                'initial = inject(initial, "EXPOSURE")\n' + mark)
    code = once(code, 'scope = dict(STAGED=staged,', 'scope = dict(retain=retain, STAGED=staged,')
    lmc_work = work / "lmc"
    run(second / "misura.py",
        [second / "protocollo.json", archive / "BKL046-WFC3-47Tuc-F606W-PSF-ali-v1.zip",
         ee, prior, runtime, lmc_work], dict(source=code, inject=inject, retain=retain))
    require(len(list(lmc_work.glob("iabj*.json"))) == 6, "LMC replay coverage")
    for result in lmc_work.glob("iabj*.json"):
        reference = (second / "rilettura-1" / result.name).read_bytes()
        require(result.read_bytes() == reference, ("LMC historical replay", result.name))
    return target


def metrics(values, scale):
    o, p = values["observed"], values["predicted"]
    require(o > 0 and p > 0 and values["oo"] > 0, "Positive wing normalization")
    square = scale*scale*values["pp"] - 2*scale*values["op"] + values["oo"]
    require(square >= -1e-10 * values["oo"], "Residual square")
    return dict(pixelL2=sqrt(max(0.0, square)/values["oo"]),
                absIntegrated=abs(scale*p-o)/o)


def evaluate(target):
    fields = {"47Tuc": {key: v for key, v in target.items() if key[0] == "iaby01kjq"},
              "LMC": {key: v for key, v in target.items() if key[0].startswith("iabj")}}
    require({key: len(rows) for key, rows in fields.items()} == {"47Tuc": 32, "LMC": 12} and
            sum(len(rows) for rows in fields.values()) == len(target), "Model and field coverage")
    result = {}
    for study, held in (("47Tuc", "LMC"), ("LMC", "47Tuc")):
        train = fields[study]
        test = fields[held]
        scales = {model: exp(median(log(v["observed"]/v["predicted"])
                                  for key, v in train.items() if key[-1] == model))
                  for model in ("circular", "focus")}
        rows = []
        for key in sorted({key[:-1] for key in test}):
            observation = dict(exposure=key[0], chip=key[1], peak=key[2])
            for model, scale in scales.items():
                values = test[(*key, model)]
                observation[model] = dict(raw=metrics(values, 1.0), transferred=metrics(values, scale))
            rows.append(observation)
        for row in rows:
            require(not isclose(row["focus"]["raw"]["pixelL2"], row["circular"]["raw"]["pixelL2"],
                                rel_tol=0, abs_tol=0), "Expected distinct models")
        summary = {model: {stage: {metric: median(row[model][stage][metric] for row in rows)
                                    for metric in ("pixelL2", "absIntegrated")}
                           for stage in ("raw", "transferred")}
                   for model in scales}
        counts = {metric: sum(row["focus"]["transferred"][metric] < row["circular"]["raw"][metric]
                             for row in rows) for metric in ("pixelL2", "absIntegrated")}
        result[study + "To" + held] = dict(trainPeaks=len(train)//2, heldPeaks=len(rows), scales=scales,
                                           summary=summary, scaledFocusBeatsRawCircular=counts, rows=rows)
    return result


if __name__ == "__main__":
    vol, provenance, runtime_path, work_path = map(Path, sys.argv[1:])
    result = evaluate(measure(vol, provenance, runtime_path, work_path))
    report = dict(schema="BKL046_WFC3_F606W_WINGS_SCALE_TRANSFER_V1", fields=2,
                  individualPeaksAreIndependentVisits=False, nativeExecutions=0,
                  scientificClosures=0, transfers=result)
    (work_path / "riscontro.json").write_text(json.dumps(report, indent=2, sort_keys=True,
                      allow_nan=False) + "\n", encoding="utf-8", newline="\n")
