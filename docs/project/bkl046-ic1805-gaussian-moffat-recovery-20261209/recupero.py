"""IC 1805 Gaussian and FWHM-matched Moffat transfer on fixed held-out stars."""
from hashlib import sha256
import json
from pathlib import Path
import sys

PIN = "c775adad7bfaf11963d15bc4fadc619802f0330c8b40fe8d9ab2e16b8c9987f8"
MODES = ("directCfa", "debayerFirst")


def exact(path, digest):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError(f"Pin differs: {path.name}")
    return raw


def main(baseline, physical, packages, dll, radius_report, m8_report, output):
    plan = json.loads(exact(Path(__file__).with_name("protocollo.json"), PIN))
    path = baseline / "trasferisci.py"
    source = exact(path, plan["driverSha256"]).decode()
    expected = json.loads(exact(baseline / "riscontro.json", plan["realGaiaReportSha256"]))
    prior = json.loads(exact(radius_report, plan["radiusCohortSha256"]))
    other = json.loads(exact(m8_report, plan["m8RecoverySha256"]))
    cohort = {channel: set(prior["summary"][channel]["stars"]) for channel in "RGB"}
    recovered = {}
    runtime = {}
    signals = {}

    def profiles(ops, x, y):
        np = ops["np"]
        runtime["np"] = np
        sigmas = plan["sigmas"]
        if list(ops["MODEL_WIDTH"]) != sigmas:
            raise ValueError("Frozen Gaussian widths differ")
        beta = plan["moffatBeta"]
        subpixel = ops["SUBPIXELS"]
        x2 = (x[..., None, None] + subpixel[:, None])**2
        y2 = (y[..., None, None] + subpixel[None, :])**2
        radial2 = x2 + y2
        alphas = [sigma*np.sqrt(2*np.log(2)/(2**(1/beta)-1)) for sigma in sigmas]
        return np.stack([ops["source"](x, y, sigma) for sigma in sigmas] +
                        [(200*(1+radial2/alpha**2)**(-beta)).mean(axis=(-2,-1)) for alpha in alphas])

    def inject(ops, model, valid, cell, taps):
        _, _, ch, _, _, mode = cell
        planes, mask = ops["sampled_native"](model, valid, ch, mode)
        result = ops["deposit"](planes, mask, taps)
        if cell in signals:
            signals[cell] += result
        else:
            signals[cell] = result.copy()

    def measure(ops, key, cal, ch, packed, common):
        if key not in cohort[ch]:
            return
        np = ops["np"]
        low, high = plan["annulus"]
        if not np.array_equal(ops["RING"], (ops["R2"] >= low**2) & (ops["R2"] < high**2)):
            raise ValueError("Frozen annulus differs")
        if plan["minimumSupport"] != .95:
            raise ValueError("Frozen support differs")
        ideal = profiles(ops, ops["GX"], ops["GY"])
        current = ops["AP"]
        try:
            for radius in plan["radii"]:
                ops["AP"] = ops["R2"] <= radius**2
                truth = ops["measure"](ideal, common)
                if truth is None or min(truth) <= 0:
                    raise ValueError("Frozen cohort lacks matched aperture reference")
                for (label, half, mode), real in packed.items():
                    stack = signals[key, cal, ch, label, half, mode]
                    if not np.array_equal(real[0], stack[0]):
                        raise ValueError("Synthetic and real footprints differ")
                    reconstructed = np.divide(stack[1:], stack[:1], out=np.zeros_like(stack[1:]),
                                              where=stack[:1] > 1e-8)
                    value = ops["measure"](reconstructed, common) / truth
                    recovered[key, cal, ch, radius, label, half, mode] = value
        finally:
            ops["AP"] = current

    hooks = {
        "        for label, (dx, dy) in zip(LABELS, ((0., 0.), *proposals[q]), strict=True):":
            "        model = profiles(ops, ops['X']+center[0], ops['Y']+center[1])",
        '                        values, mask = ops["sampled_native"](data[None], valid, channel, mode)':
            "                        inject(ops, model, valid, cell, taps)",
        "                values = {}": "                measure(ops, key, cal, channel, packed, common)",
    }
    for line, addition in hooks.items():
        if source.count(line) != 1:
            raise ValueError("Frozen Gaia replay layout changed")
        source = source.replace(line, addition+"\n"+line)
    env = dict(__name__="frozen_gaia", profiles=profiles, inject=inject, measure=measure)
    exec(compile(source, str(path), "exec"), env)
    if env["run"](physical, packages, dll, output) != expected:
        raise ValueError("The exact real-data transfer changed")

    stars = {ch:sorted(ids) for ch,ids in cohort.items()}
    models = [(kind, sigma) for kind in ("gaussian", "moffat") for sigma in plan["sigmas"]]
    np = runtime["np"]
    rows = []
    raw = {}
    m8 = {(row["channel"],row["radius"],row["calibration"],row["width"]):row
          for row in other["rows"] if row["geometry"] == "mosaic"}
    for ch in "RGB":
        for radius in plan["radii"]:
            for previous in prior["summary"][ch]["outcomes"][str(radius)]:
                cal, geo = previous["calibration"],previous["correction"]
                ratios = np.array([[[recovered[star,cal,ch,radius,geo,half,mode]
                                     for half in (0,1)] for mode in MODES] for star in stars[ch]])
                raw[f"{ch}-{radius}-{cal}-{geo}"] = ratios.tolist()
                absolute = abs(100*(ratios-1))
                p90 = np.quantile(absolute,.9,axis=(0,2))
                median = np.median(100*(ratios-1),axis=(0,2))
                for i,(kind,sigma) in enumerate(models):
                    delta = float(p90[1,i]-p90[0,i])
                    rep = previous["debayerMinusDirectPp"]
                    row = dict(channel=ch,radius=radius,calibration=cal,correction=geo,profile=kind,
                               matchedGaussianSigma=sigma,cohort=len(stars[ch]),
                               directP90=float(p90[0,i]),debayerP90=float(p90[1,i]),recoveryDeltaPp=delta,
                               medianSignedErrorsPct=median[:,i].tolist(),realRepeatabilityDeltaPp=rep,
                               repeatabilityAndRecoveryAgree=bool(delta*rep>0))
                    if kind=="gaussian" and geo=="nominal":
                        foreign=m8[ch,radius,cal,sigma]["recoveryDifferencePp"]
                        row["m8NominalRecoveryDeltaPp"]=foreign
                        row["sameNominalRecoveryDirectionAsM8"]=bool(delta*foreign>0)
                    rows.append(row)
    summary={}
    for kind in ("gaussian","moffat"):
        chosen = [r for r in rows if r["profile"]==kind]
        summary[kind] = dict(cells=len(chosen),
            directLower=sum(r["recoveryDeltaPp"]>0 for r in chosen),
            debayerLower=sum(r["recoveryDeltaPp"]<0 for r in chosen),
            directionsAgree=sum(r["repeatabilityAndRecoveryAgree"] for r in chosen),
            tied=sum(r["recoveryDeltaPp"]==0 for r in chosen))
    comparable = [r for r in rows if "m8NominalRecoveryDeltaPp" in r]
    result = dict(schema="BKL046_IC1805_GAUSSIAN_AND_MOFFAT_FLUX_RESULT_V1",protocolSha256=PIN,
                  realGaiaReportExact=True,cohort=stars,models=models,rows=rows,summary=summary,
                  crossFieldNominalGaussian=dict(cells=len(comparable),
                    sameDirection=sum(r["sameNominalRecoveryDirectionAsM8"] for r in comparable)),
                  nativeExecutions=0,scientificClosures=0)
    for name,obj in (("riscontro",result),("campioni",raw)):
        with (output/(name+".json")).open("x", encoding="utf-8", newline="\n") as file:
            json.dump(obj,file,allow_nan=False,sort_keys=True,indent=2 if name=="riscontro" else None)
            file.write("\n")


if __name__=="__main__":
    main(*(Path(value) for value in sys.argv[1:]))
