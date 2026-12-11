"""Repeat M51 reference-free endpoints on held-out stars in interlaced CFA stacks."""
from hashlib import sha256
import json
from pathlib import Path
import sys

base, packages, dll, output = map(Path, sys.argv[1:])
root = Path(__file__).parent
photometry = base / "BKL046-CFA-GaiaXP-Debayer-Colori-20261207"
m51 = base / "BKL046-M51-Ripetibilita-Senza-Riferimento-20261207" / "misura.py"
pins = {
    "protocol": "6ffa247b4ea871443d9938e53037cd64de2b9be9c375437b6ae3633bff71ffb9",
    "photometry": "ca51583d20258e0799e7735e4a891b162b46ed6899e2e267a96cbbaf73fc298f",
    "baseline": "541914afb7771171355ae9751f8f62cf123fee74a79acb4f6ed965d34002dc1e",
    "endpointProgram": "92d145ff9b34950559b109ac48d72d33bc02a007b9651559814fbd6fbe22f65b",
}


def pinned(path, key):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != pins[key]:
        raise ValueError(f"{key} SHA-256 differs")
    return raw


protocol = json.loads(pinned(root / "protocollo.json", "protocol"))
prior = json.loads(pinned(photometry / "riscontro.json", "baseline"))
driver = photometry / "confronta-gaia.py"
prefix, boundary, _ = pinned(driver, "photometry").decode("utf-8-sig").partition("\nevidence = {}")
if not boundary:
    raise ValueError("Missing photometry boundary")
scope = {"__file__": str(driver)}
exec(compile(prefix, str(driver), "exec"), scope)
np = scope["np"]
text = pinned(m51, "endpointProgram").decode("utf-8-sig")
begin, end = text.index("def endpoints(delta):"), text.index("\nquadrants =")
metrics = {"np": np}
exec(compile(text[begin:end], str(m51), "exec"), metrics)
endpoints, envelope = metrics["endpoints"], metrics["envelope"]
contrasts = {}
for field, import_flux in (("M8M20", scope["m8_data"]), ("IC1805", scope["ic_data"])):
    print("Rebuilding", field, flush=True)
    cohort = scope["join"][field]["rows"]
    targets = {row["rawId"] for row in cohort}
    if len(targets) != len(cohort):
        raise ValueError("Duplicate raw identity")
    colors = import_flux(targets)
    if scope["compare"](field, cohort, colors) != prior["fields"][field]:
        raise ValueError(f"{field} absolute-error replay differs")
    eligible = [row for row in cohort if not row["fit"]]
    chosen = [row["rawId"] for row in eligible
              if all(colors[row["rawId"]][cal]["state"]=="MEASURED" for cal in "AB")]
    if len(chosen) != prior["fields"][field]["heldoutUsed"]:
        raise ValueError("Cohort mismatch")
    by_cal = {}
    for cal in "AB":
        data = np.stack([colors[key][cal]["magnitudesByRouteHalf"] for key in chosen], axis=-1)
        if data.shape != (2,2,len(chosen)) or not np.isfinite(data).all():
            raise ValueError("Nonfinite or unexpected aperture color")
        delta = data[:,1]-data[:,0]
        scores = endpoints(delta)
        perturbation = np.linspace(-2.,2.,len(chosen))[None,None,:]
        shifts = np.asarray([[-.1,.3],[.2,-.4]])[:,:,None]
        modified = data + perturbation + shifts
        np.testing.assert_allclose(endpoints(modified[:,1]-modified[:,0]), scores, atol=2e-15, rtol=0)
        omitted = [metrics["paired_gap"](endpoints(np.delete(delta, i, axis=-1))).tolist()
                   for i in range(len(chosen))]
        by_cal[cal] = dict(endpointsMag=dict(zip(scope["MODES"], scores.tolist(), strict=True)),
                           halfMedianShiftMag=dict(zip(scope["MODES"],np.median(delta,axis=-1).tolist(),strict=True)),
                           debayerMinusDirectMag=metrics["paired_gap"](scores).tolist(),
                           singleStarDeletion=envelope(omitted), singleStarDeletionGaps=omitted)
    contrasts[field] = dict(heldOutEligible=len(eligible), measuredBothCalibrations=len(chosen),
                            pairedContrasts=len(chosen)*(len(chosen)-1)//2, calibrations=by_cal)
report = dict(schema="BKL046_CFA_REFERENCE_FREE_INTERLACED_FIELDS_RESULT_V1", pins=pins,
              fields=contrasts, endpointOrder=protocol["endpointOrder"], exactAbsoluteErrorReplay=True,
              staticReferenceInvarianceVerified=True, singleImageReplication=False,
              interlacedHalfComparisonsPerField=1, nativeExecutions=0, scientificClosures=0)
with output.open("x", encoding="utf-8", newline="\n") as out:
    json.dump(report, out, sort_keys=True, indent=2, allow_nan=False)
    out.write("\n")