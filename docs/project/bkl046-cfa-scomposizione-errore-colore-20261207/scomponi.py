"""Decompose held-out color errors across fixed interlaced halves."""
from hashlib import sha256
import json
from pathlib import Path
import sys

base, packages, dll, output = map(Path, sys.argv[1:])
root = Path(__file__).parent
bank = base / "BKL046-CFA-Ripetibilita-Colore-Campi-Indipendenti-20261207"
pins = {
    "protocol": "dd0edc46c38a8bb8ad154542bbb5101c8c9cf9b7e2244de463ef344a5075f817",
    "bankProgram": "6228024511185b48c5b399c8f3da8e9519f6a1dce78441e20702802aa9e87dc0",
    "bankResult": "c8f537b4b193d59545cfcda9ec052ac5eb13669249cbf27caf7c56249d6b21bd",
}


def pinned(path, key):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != pins[key]:
        raise ValueError(f"{key} SHA-256 differs")
    return raw


protocol = json.loads(pinned(root / "protocollo.json", "protocol"))
bank_result = json.loads(pinned(bank / "riscontro.json", "bankResult"))
text = pinned(bank / "misura.py", "bankProgram").decode("utf-8-sig")
prefix, boundary, _ = text.partition("\ncontrasts = {}")
if not boundary:
    raise ValueError("Missing color-bank boundary")
context = {"__file__": str(bank / "misura.py")}
exec(compile(prefix, context["__file__"], "exec"), context)
phot = context["scope"]
np = context["np"]
components = ("sharedZero", "sharedCentered", "halfDrift", "halfCentered", "total")


def split(error):
    common = error.mean(axis=1)
    varying = (error[:,1]-error[:,0])/2
    np.testing.assert_allclose((error**2).mean(axis=1), common**2 + varying**2, atol=2e-16, rtol=0)
    common_mean = common.mean(axis=1)
    varied_mean = varying.mean(axis=1)
    metrics = np.stack((common_mean**2, ((common-common_mean[:,None])**2).mean(axis=1),
                        varied_mean**2, ((varying-varied_mean[:,None])**2).mean(axis=1),
                        (error**2).mean(axis=(1,2))), axis=1)
    np.testing.assert_allclose(metrics[:,:4].sum(axis=1), metrics[:,4], atol=2e-16, rtol=0)
    return metrics


def values(row):
    return dict(zip(components, row.tolist(), strict=True))


results = {}
for field, rebuild in (("M8M20", phot["m8_data"]), ("IC1805", phot["ic_data"])):
    print("Rebuilding", field, flush=True)
    cohort = phot["join"][field]["rows"]
    raw_ids = {row["rawId"] for row in cohort}
    if len(raw_ids) != len(cohort):
        raise ValueError("Duplicate raw identity")
    colors = rebuild(raw_ids)
    old = context["prior"]["fields"][field]
    if phot["compare"](field, cohort, colors) != old:
        raise ValueError("Gaia absolute-error replay differs")
    chosen = [row for row in cohort if not row["fit"] and
              all(colors[row["rawId"]][cal]["state"]=="MEASURED" for cal in "AB")]
    expected = bank_result["fields"][field]
    if len(chosen) != expected["measuredBothCalibrations"]:
        raise ValueError("Held-out roster differs")
    spectra = {row["sourceId"]:row["colors"] for row in phot["prediction"]["fields"][field]["perStar"]}
    calibrations = {}
    for cal in "AB":
        measured = np.stack([colors[row["rawId"]][cal]["magnitudesByRouteHalf"] for row in chosen], axis=-1)
        temporal = measured[:,1]-measured[:,0]
        np.testing.assert_array_equal(context["endpoints"](temporal),
            [expected["calibrations"][cal]["endpointsMag"][route] for route in phot["MODES"]])
        by_response = {}
        for profile in phot["RESPONSES"][field]:
            prediction = np.asarray([spectra[row["sourceId"]][profile] for row in chosen])
            offsets = np.asarray(old["models"][profile]["offsetsFromFitCalibrationAByRoute"])
            by_zero = {}
            for name, zero in (("sharedCfaOffset", np.repeat(offsets[0],2)), ("routeSpecificOffsets", offsets)):
                residual = measured - (prediction[None,None,:]+zero[:,None,None])
                np.testing.assert_allclose(residual[:,1]-residual[:,0], temporal, atol=2e-15, rtol=0)
                all_stars = split(residual)
                gap = all_stars[1]-all_stars[0]
                leave_one = np.stack([np.diff(split(np.delete(residual, i, axis=-1)), axis=0)[0]
                                      for i in range(len(chosen))])
                by_zero[name] = dict(
                    squareMagByRoute=dict(zip(phot["MODES"], [values(x) for x in all_stars], strict=True)),
                    debayerMinusDirectSquareMag=values(gap),
                    deleteEachStarSquareMag=dict(minimum=values(leave_one.min(axis=0)),
                                maximum=values(leave_one.max(axis=0)),
                                debayerLower=values((leave_one<0).sum(axis=0)), trials=len(chosen)))
            by_response[profile] = by_zero
        calibrations[cal] = by_response
    results[field] = dict(heldOut=len(chosen), calibrations=calibrations)
report = dict(schema=protocol["schema"].replace("V1", "RESULT_V1"), pins=pins,
              fields=results, exactExternalAndTemporalReplays=True, perStarSquaredErrorIdentityVerified=True,
              halfDifferenceReferenceInvariant=True, nativeExecutions=0, scientificClosures=0)
with output.open("x", encoding="utf-8", newline="\n") as out:
    json.dump(report, out, sort_keys=True, indent=2, allow_nan=False)
    out.write("\n")