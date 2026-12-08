"""Transfer the earlier MUSE translation to Gaia IDs selected without image flux."""
import hashlib
import json
from pathlib import Path
from statistics import median
import sys

PIN = "4110c421f379d99dbe98f5f3ec7e1d890594b1404383597cec591e05c15ad245"


def read(path, expected):
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != expected:
        raise ValueError(f"SHA-256 mismatch: {path}")
    return data


def main(runtime, cubes, parent, cohort, earlier, output):
    policy = json.loads(read(Path(__file__).with_name("protocollo.json"), PIN))
    cohort_policy = json.loads(read(cohort / "protocollo.json", policy["cohortProtocolSha256"]))
    geometry = json.loads(read(cohort / "selezione.json", policy["cohortGeometrySha256"]))
    nominal = json.loads(read(cohort / "riscontro.json", policy["cohortNominalSha256"]))
    old = json.loads(read(earlier, policy["earlierOffsetResultSha256"]))
    assert geometry["pointings"].keys() == nominal["pointings"].keys() == old["pointings"].keys()
    assert not geometry["imageFluxReadForSelection"] and not old["heldOutcomesUsedForFit"]
    samples, offsets, fields = {}, {}, {}
    for name, point in geometry["pointings"].items():
        cases = old["pointings"][name]["cases"]
        fitted = [case["shiftEastNorthArcsec"] for case in cases if "shiftEastNorthArcsec" in case]
        seen = {case["heldId"] for field in old["pointings"].values() for case in field["cases"]}
        seen.update(ident for field in old["pointings"].values() for case in field["cases"] for ident in case["trainingIds"])
        selected = [row for row in point["rows"] if row["selected"]]
        assert not seen.intersection(row["sourceId"] for row in selected)
        offset = [median(axis) for axis in zip(*fitted)] if len(fitted) >= policy["minimumEarlierTrainedCases"] else None
        samples[name] = selected if offset is not None else []
        offsets[name] = offset
        fields[name] = dict(earlierFits=fitted, fixedOffsetEastNorthArcsec=offset, geometrySelected=len(selected))
    code = read(parent / "misura.py", cohort_policy["parentCodeSha256"]).decode()
    for before, after in [
        ('for sample in prior["byCube"][name]["rows"]:', 'for sample in cohort[name]:'),
        ('previousCrossInstrumentRejections=sample["reasons"],', 'freshGaiaCohort=True,'),
        ('                pix=projection.world_to_pixel(origin)',
         '                east,north=offsets[name]\n'
         '                origin=origin.spherical_offsets_by(east*u.arcsec,north*u.arcsec)\n'
         '                pix=projection.world_to_pixel(origin)'),
    ]:
        assert code.count(before) == 1
        code = code.replace(before, after)
    scope = dict(__file__=str(parent / "misura.py"), __name__="m8_pinned_parent", cohort=samples, offsets=offsets)
    exec(compile(code, scope["__file__"], "exec"), scope)
    draft = output.with_suffix(".raw.json")
    sources = parent / "sorgenti"
    scope["main"](runtime, cubes, sources / "gaia.csv", sources / "tentativi-gaia.json", sources / "produttore-muse.py", draft)
    report = json.loads(draft.read_bytes())
    for name, field in fields.items():
        shifted = report["pointings"][name]
        nominal_rows = {row["sourceId"]: row for row in nominal["pointings"][name]["rows"]}
        assert [row["sourceId"] for row in shifted["rows"]] == [row["sourceId"] for row in samples[name]]
        field.update(independentStableSources=shifted["independentStableSources"], evaluatedControls=shifted["evaluatedControls"],
                     stableControls=shifted["stableControls"], profiles=[
                         dict(sourceId=row["sourceId"], nominal=nominal_rows[row["sourceId"]]["passbands"], shifted=row["passbands"])
                         for row in shifted["rows"]
                     ])
    result = dict(schema="BKL046_M8_MUSE_GAIA_FIXED_OFFSET_NEW_COHORT_V1", protocolSha256=PIN, pointings=fields,
                  cohortIdsDisjoint=True, offsetFitOnNewCohort=False, nativeExecutions=0, scientificClosures=0)
    with output.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(result, stream, indent=2, sort_keys=True, allow_nan=False)
        stream.write("\n")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
