"""Evaluate MUSE stellar cores in spectral planes held out from the fine grid fits."""
from hashlib import sha256
import json
from math import hypot
from pathlib import Path
import sys

PIN = "c46fd415e703bd078be65028c746f3a07748bbe766176d4e92f449918d1de514"


def read(path, expected):
    data = path.read_bytes()
    if sha256(data).hexdigest() != expected:
        raise ValueError(f"SOURCE_PIN: {path}")
    return data


def main(runtime, cubes, parent, cohort, fine, output):
    policy = json.loads(read(Path(__file__).with_name("protocollo.json"), PIN))
    original = json.loads(read(parent / "protocollo.json", policy["coreProtocolSha256"]))
    before = json.loads(read(fine / "riscontro.json", policy["fineReportSha256"]))
    geometry = json.loads(read(cohort / "selezione.json", policy["cohortGeometrySha256"]))
    product = policy["expectedProduct"]
    freeze = before["pointings"][product]
    low, high = policy["heldAirAngstrom"]
    assert all(high < lo or hi < low for lo,hi in original["continuumWindowsAirAngstrom"])
    assert before["originalAcceptanceRadiusArcsec"] == original["maxCoreCentroidArcsec"]
    selection = [row for row in geometry["pointings"][product]["rows"] if row["selected"]]
    assert [row["sourceId"] for row in selection] == [row["sourceId"] for row in freeze["comparisons"]]
    replacement = (
        '            windows=[(wave>=held_limits[0])&(wave<=held_limits[1])]\n'
        '            observed_planes.extend(map(float,wave[windows[0]]))\n'
        '            assert len(observed_planes)>=min_channels'
    )
    code = read(parent / "misura.py", policy["coreCodeSha256"]).decode()
    for old,new in [
        ('    for i,(name,digest) in enumerate(manifest,1):',
         '    for i,(name,digest) in enumerate(manifest,1):\n        if name != target_product:\n            continue'),
        ('    prior=json.loads(read(reference,policy["prevGaiaAttemptsSha256"]))',
         '    policy["centroidGridArcsec"]=fine_grid\n    prior=json.loads(read(reference,policy["prevGaiaAttemptsSha256"]))'),
        ('            windows=[(wave>=a)&(wave<=b) for a,b in policy["continuumWindowsAirAngstrom"]]\n'
         '            windows.append(windows[0]|windows[1])\n'
         '            assert min(k.sum() for k in windows)>=16',
         replacement),
        ('zip(("blue","red","pooled"),windows,strict=True)', 'zip(("held",),windows,strict=True)'),
        ('for sample in prior["byCube"][name]["rows"]:', 'for sample in target_selection:'),
        ('previousCrossInstrumentRejections=sample["reasons"],', 'freshGaiaCohort=True,'),
        ('                pix=projection.world_to_pixel(origin)',
         '                east,north=fixed_offset\n'
         '                origin=origin.spherical_offsets_by(east*u.arcsec,north*u.arcsec)\n'
         '                pix=projection.world_to_pixel(origin)'),
    ]:
        assert code.count(old) == 1, old
        code = code.replace(old,new)
    limits = policy["acceptance"]
    planes = []
    scope = dict(__file__=str(parent / "misura.py"), __name__="muse_held", target_product=product,
                 fine_grid=before["fineGridArcsec"], observed_planes=planes, min_channels=limits["minimumHeldChannels"],
                 held_limits=(low,high), target_selection=selection, fixed_offset=freeze["fixedOffsetEastNorthArcsec"])
    exec(compile(code, scope["__file__"], "exec"), scope)
    draft = output.with_suffix(".raw.json")
    sources = parent / "sorgenti"
    scope["main"](runtime, cubes, sources / "gaia.csv", sources / "tentativi-gaia.json", sources / "produttore-muse.py", draft)
    assert len(planes) >= limits["minimumHeldChannels"] and sorted(set(planes)) == planes
    held = json.loads(draft.read_bytes())["pointings"][product]
    assert [row["sourceId"] for row in held["rows"]] == [row["sourceId"] for row in freeze["comparisons"]]
    rows = []
    for prior,row in zip(freeze["comparisons"],held["rows"],strict=True):
        base = prior["bands"]["pooled"]["fine"]
        hit = row["passbands"]["held"]
        prior_pass = all(item["fine"]["status"] == "EVALUATED" for item in prior["bands"].values())
        delta_fwhm = hit["gaussianFwhmArcsec"] - base["gaussianFwhmArcsec"] if "gaussianFwhmArcsec" in hit else None
        delta_offset = hypot(*(a-b for a,b in zip(hit["gaiaOffsetArcsec"],base["gaiaOffsetArcsec"],strict=True))) if "gaiaOffsetArcsec" in hit else None
        same = (prior_pass and hit["status"] == "EVALUATED"
                and abs(delta_fwhm) <= limits["maxDifferenceFwhmArcsec"]
                and delta_offset <= limits["maxShiftDifferenceArcsec"])
        rows.append(dict(sourceId=row["sourceId"], earlierCoreAccepted=prior_pass, priorPooled=base, held=hit,
                         fwhmDifferenceArcsec=delta_fwhm, centroidDifferenceArcsec=delta_offset,
                         agreesWithPrior=bool(same), controls=row["controls"]))
    consistent = sum(row["agreesWithPrior"] for row in rows)
    meets = (consistent >= limits["minimumConsistentPriorStars"]
             and held["evaluatedControls"] >= limits["minimumEvaluatedControls"]
             and held["stableControls"] <= limits["maximumPassingControls"])
    result = dict(schema="BKL046_M8_MUSE_HELD_CONTINUUM_CORE_V1", protocolSha256=PIN, product=product,
                  fixedOffsetEastNorthArcsec=freeze["fixedOffsetEastNorthArcsec"], heldWavelengthsAirAngstrom=planes,
                  priorStarCores=sum(row["earlierCoreAccepted"] for row in rows), consistentStarCores=consistent,
                  evaluatedHeldControls=held["evaluatedControls"], passingHeldControls=held["stableControls"],
                  rows=rows, heldSpectralCriterionMet=meets, independentExposure=False, diffusePsfVerified=False,
                  scientificClosures=0, nativeExecutions=0)
    with output.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(result,stream,indent=2,sort_keys=True,allow_nan=False)
        stream.write("\n")


if __name__ == "__main__":
    main(*(Path(value) for value in sys.argv[1:]))