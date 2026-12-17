"""Compare the projected long saturation footprint with the short DQ plane."""
from hashlib import sha256
import json
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parent
PLAN = "2b4bc9239381b30b71fc458427a0fb52dee1ba43dac894cc0ec253d81bd4d224"
ASTROMETRY = ROOT.parent / "BKL046-GO9433-Scie-Astometria-20261210"
SCIENCE = "8e2616974cf4b4e7520708293a5379b03c8f1bf296928ba3433416b86ee584ea"
REPORT = "640f90e30a190a921a74f3e84df50ead0f1af902400c2547936123b994954104"


def checked(path, expected):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != expected:
        raise ValueError(f"Fixed input differs: {path.name}")
    return raw


def overlap(np, flags, w1, w2, offset, points, peaks):
    projected = w1.all_world2pix(w2.all_pix2world(points - offset, 0), 0, quiet=True, maxiter=30, tolerance=1e-5)
    if projected.shape != points.shape or not np.isfinite(projected).all():
        raise ValueError("Nonfinite projection of the long trail")
    pixels = np.unique(np.rint(projected).astype(int), axis=0)

    def measure(shift):
        x, y = pixels.T
        x = x + shift
        if np.any((x < 1) | (x >= flags.shape[1] - 1) | (y < 1) | (y >= flags.shape[0] - 1)):
            return {"status": "short-edge", "shiftX": shift}
        around = np.stack([flags[y + dy, x + dx] for dy in (-1, 0, 1) for dx in (-1, 0, 1)])
        direct = flags[y, x]
        return {"status": "measured", "shiftX": shift, "distinctPixels": len(x),
                "short256Direct": int(((direct & 256) != 0).sum()),
                "short256WithinOne": int(np.any((around & 256) != 0, axis=0).sum()),
                "short256And4096Direct": int(((direct & 4352) == 4352).sum()),
                "short256And4096WithinOne": int(np.any((around & 4352) == 4352, axis=0).sum())}

    saturated = []
    for peak in peaks:
        if peak["status"] != "peak" or not (peak["dq"] & 256):
            continue
        x, y = peak["position"]
        if int(flags[y, x]) != peak["dq"]:
            raise ValueError("Frozen short peak DQ differs")
        d = np.abs(pixels - [x, y])
        saturated.append({"position": [x, y], "dq": peak["dq"],
                          "distanceLinfPixels": int(np.min(d.max(axis=1)))})
    return {"longPixels": len(points), "shortDistinctPixels": len(pixels),
            "regions": [measure(shift) for shift in (0,-20,20)], "priorSaturatedPeaks": saturated}


if __name__ == "__main__":
    archive, dependencies, output = map(Path, sys.argv[1:])
    checked(ROOT / "PROTOCOLLO.md", PLAN)
    previous = ROOT.parent / "BKL046-GO9433-Scie-Picchi-Nativi-20261210/riscontro.json"
    prior = json.loads(checked(previous, REPORT))
    peaks = {(row["visit"], row["ordinal"]): row["shortPeaks"] for row in prior["rows"]}
    source = ASTROMETRY / "misura.py"
    code = checked(source, SCIENCE).decode()
    match = 'result.append({"visit": label, "ordinal": ordinal, "sameChipCandidates": near})'
    if code.count(match) != 1:
        raise ValueError("Frozen search boundary differs")
    code = code.replace(match, '''result.append({"visit": label, "ordinal": ordinal, "sameChipCandidates": near,
                     "dqOverlap": overlap(np,adq,w1,w2,offset,points,peaks[label,ordinal])})''')
    replay = {"__name__": "pinned_proximity", "__file__": str(source), "overlap": overlap, "peaks": peaks}
    exec(compile(code, str(source), "exec"), replay)
    geometry = json.loads(checked(archive / "BKL046-GO9433-scie-chip-intero-20261203/riscontro.json", replay["GEOMETRY"]))
    short_ref = ROOT.parent / "BKL046-GO9433-Scie-Riferimento-Breve-20261210/riscontro.json"
    reference = json.loads(checked(short_ref, replay["REFERENCE"]))
    refs = {(row["visit"], row["ordinal"]): row for row in reference["rows"]}
    source = archive / "bkl046-ngc104-go9433-aperture-v762/flux-aperture.py"
    code = checked(source, replay["PROGRAM"]).decode().split("\none,reg1=visit(", 1)[0]
    sys.argv = [str(source), str(archive / "bkl046-ngc104-go9433-fits-v756"),
                str(archive / "bkl046-ngc104-go9433-short-matches-v757/short-matches.json"),
                str(output), str(dependencies), str(archive / "bkl046-ngc104-go9433-pam-v759")]
    api = {"__name__": "pinned_short_registration", "__file__": str(source)}
    exec(compile(code, str(source), "exec"), api)
    rows = [row for pair in replay["PAIRS"] for row in replay["compare"](api, geometry["observations"], refs, *pair)]
    expected = [{k:v for k,v in row.items() if k != "shortPeaks"} for row in prior["rows"]]
    if [{k:v for k,v in row.items() if k != "dqOverlap"} for row in rows] != expected:
        raise ValueError("Frozen proximity analysis did not reproduce")
    result = {"schema": "BKL046_GO9433_EXTENDED_TRAIL_SHORT_DQ_OVERLAP_V1", "protocolSha256": PLAN,
              "previousPeakReportSha256": REPORT, "rows": rows, "sourcePhysicallyIdentified": False,
              "nativeExecutions": 0, "scientificClosures": 0}
    with output.open("x", encoding="utf-8", newline="\n") as writer:
        json.dump(result, writer, sort_keys=True, indent=2, allow_nan=False)
        writer.write("\n")
