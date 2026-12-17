"""Compare frozen ZTF sky medians with topocentric Sun and Moon geometry."""
import csv
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
from statistics import median
import sys

PAIR = Path("O:/BKL046-ZTF-M20-Coppia-Indipendente-20261207")
LOG = Path("O:/BKL046-ZTF-M20-Log-Pipeline-20261207/riscontro.json")
PINS = {
    "roster": "9cced7aaba93aa1500bfa69ccc68d13355d7f78793eacb89f7c7810d881ffcb2",
    "independentSelection": "739ad1659a74394161fb6273eea3f2522b472601020ef5e5861ade5354eaeda5",
    "logPipeline": "a78de61a34678697c24a137efabecd73bc91f32c968528c1a595a9265cb5a6e7",
}


def pinned(path, expected):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != expected:
        raise ValueError(f"Unexpected source: {path.name}")
    return raw


def run(output):
    rows = list(csv.DictReader(StringIO(pinned(PAIR / "roster.csv", PINS["roster"]).decode("utf-8-sig"))))
    metadata = {r["filefracday"]: r for r in rows}
    if len(rows) != len(metadata) or len(rows) != 377:
        raise ValueError("Unexpected ZTF catalogue scope")
    selected = json.loads(pinned(PAIR / "riscontro.json", PINS["independentSelection"]))
    pipeline = json.loads(pinned(LOG, PINS["logPipeline"]))
    if any(row["nativeExecutions"] or row["scientificClosures"] for row in (selected, pipeline)):
        raise ValueError("Unexpected promotion")
    original = {ref: row["correctedSkyMedianDn"] for ref, row in pipeline["logStatistics"]["8"].items()}
    independent = {row["ref"]: row["medianGoodPixelDn"] for row in selected["observations"]
                   if row["status"] == "OBSERVED"}
    if set(original) & set(independent) or len(original) != 4 or len(independent) != 7:
        raise ValueError("Unexpected independent log records")
    cohort_ids = [("original", ref, v) for ref, v in original.items()]
    cohort_ids += [("separateSelection", ref, v) for ref, v in independent.items()]
    sys.path.insert(0, "O:/BKL046-ACS-WFC-runtime-7.2.0")
    from astropy import units as u
    from astropy.coordinates import AltAz, EarthLocation, SkyCoord, get_body
    from astropy.time import Time
    from astropy.utils import iers
    iers.conf.auto_download = False
    site = EarthLocation.from_geodetic(-116.863 * u.deg, 33.356 * u.deg, 1706 * u.m)
    cases = []
    for group, ref, level in sorted(cohort_ids, key=lambda row: row[1]):
        row = metadata[ref]
        if (row["field"], row["ccdid"], row["qid"], row["filtercode"], float(row["exptime"])) != (
            "282", "8", "1", "zr", 30.0
        ):
            raise ValueError("Exposure does not match the science domain")
        time = Time(float(row["obsjd"]), format="jd", scale="utc") + float(row["exptime"]) * .5 * u.s
        frame = AltAz(obstime=time, location=site, pressure=0 * u.hPa)
        target = SkyCoord(float(row["crval1"]) * u.deg, float(row["crval2"]) * u.deg).transform_to(frame)
        moon = get_body("moon", time, site, ephemeris="builtin").transform_to(frame)
        sun = get_body("sun", time, site, ephemeris="builtin").transform_to(frame)
        cases.append(dict(group=group, exposure=ref, nightUtc=ref[:8], logSkyDn=level,
                          timeMidUtc=time.isot, headerAirmass=float(row["airmass"]),
                          geometricTargetAltitudeDeg=float(target.alt.deg),
                          geometricMoonAltitudeDeg=float(moon.alt.deg),
                          geometricSunAltitudeDeg=float(sun.alt.deg),
                          moonSeparationDeg=float(moon.separation(target).deg),
                          archiveMoonIlluminatedFraction=float(row["moonillf"]),
                          archiveMoonExcessSkyBrightness=float(row["moonesb"])))
    focus = [next(row for row in cases if row["exposure"] == ref)
             for ref in (pipeline["brightExposure"], selected["selected"]["bright"])]
    by_moon = {}
    for label, above in (("geometricMoonAboveHorizon", True), ("geometricMoonBelowHorizon", False)):
        subset = [r for r in cases if (r["geometricMoonAltitudeDeg"] > 0) == above]
        levels = {date: median(r["logSkyDn"] for r in subset if r["nightUtc"] == date)
                  for date in sorted({r["nightUtc"] for r in subset})}
        by_moon[label] = dict(nights=len(levels), exposures=len(subset),
                             medianNightSkyDn=median(levels.values()), nightMediansDn=levels)
    if sum(r["nights"] for r in by_moon.values()) != len({r["nightUtc"] for r in cases}):
        raise ValueError("A night crosses the lunar horizon within the sample")
    result = dict(schema="BKL046_ZTF_M20_ILLUMINATION_GEOMETRY_V1", pins=PINS, cases=cases,
        summaryByMoonHorizon=by_moon,
        archiveMoonExcessValues=sorted({r["archiveMoonExcessSkyBrightness"] for r in cases}),
        originalAndSeparateBrightControls=focus, nights=len({row["nightUtc"] for row in cases}),
        medianSkyDnBySunAltitude={
            label: median(r["logSkyDn"] for r in cases if predicate(r))
            for label, predicate in (("sunBelow18Deg", lambda r: r["geometricSunAltitudeDeg"] < -18),
                                     ("sunAtOrAbove18DegBelowHorizon", lambda r: r["geometricSunAltitudeDeg"] >= -18))
            if any(predicate(r) for r in cases)
        },
        geometryOnly=True, weatherIndependentlyMeasured=False, starflatPixelsAvailable=False,
        nativeExecutions=0, scientificClosures=0)
    raw = (json.dumps(result, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()
    if output.exists():
        if output.read_bytes() != raw:
            raise ValueError("Replay differs")
    else:
        with output.open("xb") as writer:
            writer.write(raw)
    print(sha256(raw).hexdigest())


if __name__ == "__main__":
    run(Path(sys.argv[1]))
