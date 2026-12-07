"""Propagate held NGC 1850 covariance to a fixed pseudo-line amplitude."""
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import sys

PIN = "cade8e38b8c6403abe9e85dd39e384f605d0f17dcaf83eddd395179384a3e8b5"
PREVIOUS_RESULT = "9c2b15f1f070735cec8bf1a15989a7f26dca2cb0875fa6218b5bf282b16de397"

def checked(path, expected):
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != expected:
        raise ValueError(f"Digest mismatch: {path.name}")
    return raw

def main(runtime, cubes, roster, held_source, protocol):
    sys.path.insert(0, str(runtime))
    import numpy as np
    plan = json.loads(checked(protocol, PIN))
    driver = checked(held_source / "verifica.py", plan["heldBandDriverSha256"]).decode("ascii")
    held_plan = held_source / "protocollo.json"
    held = json.loads(checked(held_plan, plan["heldBandProtocolSha256"]))
    previous = json.loads(checked(held_source / "riscontro.json", PREVIOUS_RESULT))
    centers = dict(zip(map(tuple, held["heldWindowsAngstrom"]), plan["centersAngstrom"], strict=True))
    step = plan["samplingAngstrom"]
    end = "                        tests.append(dict(cutout=entry"
    if driver.count(end) != 1:
        raise ValueError("Held evaluation interface differs")

    records, spectral = [], {}

    def audit(entry, parity, window, x, y, w, flux, variance, size, chosen, matrix, patches, train_windows, fit):
        key = entry["name"], parity, size
        if key not in spectral:
            window_rhos = []
            for train_window in train_windows:
                samples = []
                for _, _, train_w, train_flux, train_v in patches[train_window,1-parity]:
                    r, _ = fit(train_w, train_flux[:, chosen].sum(axis=1), train_v[:, chosen].sum(axis=1))
                    adjacent = np.isclose(np.diff(train_w), step, rtol=0, atol=1e-8)
                    a, b = r[:-1][adjacent], r[1:][adjacent]
                    denominator = np.linalg.norm(a) * np.linalg.norm(b)
                    if len(a) < 3 or denominator <= 0:
                        raise ValueError("Degenerate training autocorrelation")
                    samples.append(float(a @ b / denominator))
                window_rhos.append(float(np.mean(samples)))
            rho = float(np.mean(window_rhos))
            if abs(rho) > plan["maxAbsoluteRho"]:
                raise ValueError("AR1 estimate outside frozen domain")
            spectral[key] = rho

        var = variance[:, chosen]
        summed = var.sum(axis=1)
        aperture = flux[:, chosen].sum(axis=1)
        sigma = np.sqrt(summed)
        template = np.exp(-4*np.log(2)*((w-centers[window])/plan["fwhmAngstrom"])**2)
        template /= np.sum(template) * step
        design = np.column_stack((np.ones_like(w), w-w.mean(), template)) / sigma[:, None]
        q, r = np.linalg.qr(design, mode="reduced")
        estimator = np.linalg.solve(r, q.T)[2]
        if not np.allclose(estimator @ design, [0,0,1], rtol=0, atol=1e-10):
            raise ValueError("Pseudo-line estimator does not isolate integrated amplitude")
        amplitude = float(estimator @ (aperture / sigma))
        weights = np.sqrt(var / summed[:, None])
        sub = matrix[np.ix_(chosen, chosen)]
        covariance = weights @ sub @ weights.T
        lag_units = np.abs(w[:, None] - w[None, :]) / step
        lag = np.rint(lag_units).astype(int)
        if not np.allclose(lag_units, lag, rtol=0, atol=1e-8):
            raise ValueError("Channels are not aligned to the frozen spectral sampling")
        rho = spectral[key]
        variances = dict(stat=float(estimator @ estimator),
                         localSpatial=float((estimator * estimator) @ np.diag(covariance)),
                         localSeparable=float(estimator @ (covariance * rho**lag) @ estimator))
        if min(variances.values()) <= 0:
            raise ValueError("Nonpositive line variance")
        results = {name:dict(predictedSigma=value**0.5, z=amplitude/value**0.5) for name,value in variances.items()}
        records.append(dict(cutout=entry["name"], product=entry["product"], window=list(window),
            pixel=[x,y], apertureWidth=size, amplitude=amplitude, trainingLag1=rho, model=results))

    injected = ("                        audit(entry, parity, window, x, y, w, flux, variance, size, "
                "chosen, matrix, patches, train_windows, fit)\n")
    scope = dict(__name__="frozen_held_bands", audit=audit)
    exec(compile(driver.replace(end, injected+end), "held-bands-driver", "exec"), scope)
    replayed = scope["main"](runtime, cubes, roster, held_plan)
    normalized = json.loads(json.dumps(replayed))
    if normalized != previous or len(records) != len(previous["results"]):
        raise ValueError("Held continuum evidence did not reproduce")

    groups = defaultdict(list)
    for row in records:
        band = f"{row['window'][0]}-{row['window'][1]}"
        for group in ("pooled", band, row["product"]):
            groups[group,row["apertureWidth"]].append(row)
    summary = defaultdict(dict)
    for (group, width), rows in sorted(groups.items()):
        results = {}
        for name in plan["models"]:
            z = np.array([row["model"][name]["z"] for row in rows])
            exceed = int(np.sum(np.abs(z) > plan["diagnosticAbsoluteZ"]))
            results[name] = dict(cases=len(z), absoluteZ95=float(np.quantile(np.abs(z),0.95)),
                outsideNominal95=exceed, fractionOutsideNominal95=exceed/len(z),
                positiveOutside=int(np.sum(z>plan["diagnosticAbsoluteZ"])),
                negativeOutside=int(np.sum(z<-plan["diagnosticAbsoluteZ"])))
        summary[group][width] = results
    return dict(schema="BKL046_MUSE_HELD_PSEUDOLINE_UNCERTAINTY_RESULT_V1", protocolSha256=PIN,
                continuumReportReplayed=True, cases=records, summary=dict(summary), scientificClosures=0,
                nativeExecutions=0, windowsCertifiedNull=False)

if __name__ == "__main__":
    *inputs, output = map(Path, sys.argv[1:])
    report = main(*inputs)
    with output.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(report, out, sort_keys=True, indent=2, allow_nan=False)
        out.write("\n")
