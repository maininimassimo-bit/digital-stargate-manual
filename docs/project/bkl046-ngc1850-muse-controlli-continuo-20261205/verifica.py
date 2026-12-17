"""Check whether NGC 1850's held-out contrasts survive line-window replacement."""
from hashlib import sha256
import json
from itertools import product
from math import expm1, isclose, isfinite, log
from pathlib import Path
from statistics import median
import sys

root, output = map(Path, sys.argv[1:])


def checked(folder, leaf, digest):
    raw = (root / folder / leaf).read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError(f"{leaf}: digest mismatch")
    return json.loads(raw)


line_pin = "e5137ad1bc54d14526f775698bffe39ca45adb4286e2b63201cf56c97dc035a3"
line = checked("BKL046-SPCC-NGC1850-MUSE-righe-v689","riscontro.json",line_pin)
prior_name = "BKL046-NGC1850-MUSE-controlli-trattenuti-20261205"
prior_digest = "9ae5d82a0fe138a733a881349b800f671ebe040615adbe60d4c45e1123435c94"
prior = checked(prior_name,"riscontro-a.json",prior_digest)
reference = line["reference"]
target = line["star"]
wavelengths = line["rawFluxCounts"]
if prior["reference"] != reference or prior["target"] != target:
    raise ValueError("The reference or target identity differs")
control_ids = sorted(set(wavelengths[reference])-{target})
band_pairs = [("F502N","F656N"),("F673N","F656N"),("F673N","F502N")]
treatments = ("full","narrow","wide")


def log_color(census, star, model, method, numerator, denominator):
    def get(band):
        values = census[star][model][band]
        value = values["full"] if method=="full" else values["replaced"][method]
        if not isfinite(value) or value<=0:
            raise ValueError("Invalid passband integral")
        return value
    return log(get(numerator))-log(get(denominator))


results = []
for visit,census in sorted(wavelengths.items()):
    if visit==reference:
        continue
    for method, (numerator,denominator) in product(treatments,band_pairs):
        band=f"{numerator}/{denominator}"
        counts=0
        target_values=[]
        max_diff=0
        for model, held in product(sorted(census[target]),control_ids):
            changes = {
                star: log_color(census,star,model,method,numerator,denominator)-
                      log_color(wavelengths[reference],star,model,method,numerator,denominator)
                for star in (target,*control_ids)
            }
            norm = median(changes[star] for star in control_ids if star!=held)
            t=changes[target]-norm
            c=changes[held]-norm
            result = 100*expm1(t)
            wins=abs(t)>abs(c)
            original, = [x for x in prior["visits"][visit][band][model]["trials"] if x["heldOut"]==held]
            if method=="full" and (original["targetLargerAbsoluteLogDeviation"]!=wins or not
               isclose(original["targetPercent"],result,rel_tol=0,abs_tol=1e-12)):
                raise ValueError("The unmodified projection did not replay")
            max_diff=max(max_diff,abs(original["targetPercent"]-result))
            target_values.append(result)
            counts+=wins
        if len(target_values)!=25:
            raise ValueError("Number of held-out trials differs")
        results.append({"visit":visit,"color":band,"treatment":method,
                        "targetLargerAbsoluteLogCount":counts,"targetNegativeCount":sum(v<0 for v in target_values),
                        "maxAbsoluteShiftFromFullPercentagePoints":max_diff,
                        "targetRangePercent":[min(target_values),max(target_values)]})
report={"schema":"BKL046_NGC1850_MUSE_HELD_OUT_REPLACED_CONTINUUM_V1",
        "sourceSHA256":line_pin,"priorSHA256":prior_digest,
        "reference":reference,"cases":results,"windowsAirAngstrom":line["windowsAirAngstrom"],
        "independentInstrumentReference":False,"scientificClosure":False,
        "scope":"Two frozen continuum windows and five overlapping held-out controls; compares aperture-integrated visit changes without causal attribution."}
with output.open("x", encoding="utf-8", newline="\n") as f:
    json.dump(report,f,indent=2,sort_keys=True)
    f.write("\n")
