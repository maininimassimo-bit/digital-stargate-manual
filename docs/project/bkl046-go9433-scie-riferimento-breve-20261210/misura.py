"""Use the paired short exposures as a fixed-aperture reference for four long trails."""
from hashlib import sha256
import json
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parent
PLAN = "2c2848edb10af19ad31e127b811804f281367d307be27e3095428ea2ee0d7e7e"
PRIOR = "723ac490fa92bfc36460ed4e8d32980a38ad4c67b2c4c962465ea1bf759a5aa9"
PROGRAM = "823b4d65f2495b30b55ada5a48bc2f5e86de023abc869ac6be0f6a5d9e5e5783"
PAIRS = (("visit01", "j6mf01b0q", "j6mf01b1q", "first", "sourceExtension"),
         ("visit95", "j6mf95l3q", "j6mf95l4q", "second", "targetExtension"))


def checked(path, expected):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != expected:
        raise ValueError(f"Fixed input differs: {path.name}")
    return raw


def aperture(api, image, flags, error, pam, shape, sky, long_counts):
    np = api["np"]
    if np.any(flags[shape]) or not np.isfinite(image[shape]).all():
        return {"status": "short-aperture-dq-or-nonfinite"}
    flux = float(np.sum((image[shape].astype(np.float64) - sky) * pam[shape], dtype=np.float64))
    if flux <= 0:
        return {"status": "nonpositive-short-flux"}
    try:
        sigma, pixel, bg = api["conditional_sigma"](image, flags, error, pam, shape)
    except ValueError as error:
        return {"status": "short-uncertainty-refused", "reason": str(error)}
    peaks = api["local_neighbours"](image, flags, error, shape, sky)
    ratios = {name: long_counts[key] / (34 * flux) for name, key in
              (("only256", "only256RecordedElectrons"), ("includingMixed", "allRecordedElectrons"))}
    return {"status": "measured", "shortElectrons": flux, "shortConditionalSigmaElectrons": sigma,
            "shortSigmaComponentsElectrons": [pixel, bg], "componentToScaledShortAperture": ratios,
            "shortPeaksAtOrAboveFivePercent": sum(peak["relativeCoreFlux"] >= .05 for peak in peaks)}


if __name__ == "__main__":
    archive, dependencies, output = map(Path, sys.argv[1:])
    checked(ROOT / "PROTOCOLLO.md", PLAN)
    report_file = ROOT.parent / "BKL046-GO9433-Scie-Fondo-Bilaterale-20261210/riscontro.json"
    prior = json.loads(checked(report_file, PRIOR))
    cases = {(row["visit"], row["ordinal"]): row for row in prior["observations"]}
    source = archive / "bkl046-ngc104-go9433-aperture-v762/flux-aperture.py"
    code = checked(source, PROGRAM).decode().split("\none,reg1=visit(", 1)[0]
    original = "            status[i]=compare(p1,p2,a,adq,b,bdq,pams[chip],ae,be)"
    if code.count(original) != 1 or len(cases) != 4:
        raise ValueError("Frozen cohort or traversal differs")
    code = code.replace(original, "            status[i]=reference(i,p1,p2,a,adq,ae,pams[chip],chip)")
    api = {"__name__": "pinned_short_aperture", "__file__": str(source)}
    sys.argv = [str(source), str(archive / "bkl046-ngc104-go9433-fits-v756"),
                str(archive / "bkl046-ngc104-go9433-short-matches-v757/short-matches.json"),
                str(output), str(dependencies), str(archive / "bkl046-ngc104-go9433-pam-v759")]
    exec(compile(code, str(source), "exec"), api)
    np = api["np"]
    rows = []
    for label, *pair in PAIRS:
        def reference(i, p1, p2, *args):
            image, flags, err, weight, chip = args
            frozen = cases.get((label, i))
            if frozen is None:
                return None
            if [int(v) for v in np.rint(p2)] != frozen["center"] or chip != frozen["chip"]:
                raise ValueError("Frozen registered source did not reproduce")
            named = {"visit": label, "ordinal": i, "chip": chip}
            arrays = [api["stamp"](plane, p1) for plane in (image, flags, err, weight)]
            if any(array is None for array in arrays):
                return {**named, "status": "short-stamp-edge"}
            a, dq, ae, pam = arrays
            sky = api["sky"](a, dq)
            if sky is None:
                return {**named, "status": "short-background-refused"}
            long_counts, = [count for count in frozen["countDiagnostic"] if count["flankGap"] == 10]
            return {**named, "status": "measured-background",
                    "apertures": {str(r): aperture(api, a, dq, ae, pam, api["rsq"] <= r*r, sky, long_counts)
                                  for r in (5, 7, 9)}}

        api["reference"] = reference
        results, _ = api["visit"](*pair)
        rows.extend(results[i] for visit, i in cases if visit == label)
    report = {"schema": "BKL046_GO9433_EXTENDED_TRAIL_SHORT_REFERENCE_V1", "protocolSha256": PLAN,
              "previousComponentReportSha256": PRIOR, "exposureRatio": 34, "rows": rows,
              "absoluteFluxVerified": False, "nativeExecutions": 0, "scientificClosures": 0}
    with output.open("x", encoding="utf-8", newline="\n") as writer:
        json.dump(report, writer, sort_keys=True, indent=2, allow_nan=False)
        writer.write("\n")
