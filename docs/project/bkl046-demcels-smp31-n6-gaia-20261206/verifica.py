"""Check Gaia identities and crowding for the pinned full-amplifier N6 sample."""
from csv import DictReader
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
from statistics import median
import sys

sys.path.insert(0,sys.argv[1])
from astropy.coordinates import SkyCoord
from astropy import units as u
from astropy.time import Time

ROOT = Path(__file__).parent
PRIOR = ROOT.parent/"BKL046-DeMCELS-SMP31-N6-controlli-luminosi-20261206/riscontro.json"
PRIOR_SHA = "a5df6d0edeb79ea20f12f87d53d95761cb32b5b8dca960b9b3c455fc336d1e69"
CATALOG_PINS = {
    "esa.csv": "e1a2c2dc04e2d5788ee9a56c32acb5faeba7d2950e2a5aeedc3cbb3e5672e4ff",
    "gavo.csv": "a21c3afcea05ffb23b208017dc1893d2e5279d7c2c4371adf9206b32506e2302",
}
EPOCH = Time("2019-01-09T05:05:49", scale="utc").jyear


def read_pin(path, expected):
    data = path.read_bytes()
    if sha256(data).hexdigest() != expected:
        raise ValueError(f"{path}: different bytes")
    return data


def catalog(name):
    stream = StringIO(read_pin(ROOT/name, CATALOG_PINS[name]).decode("utf-8-sig"))
    rows = list(DictReader(stream))
    identities = {r["source_id"]: r for r in rows}
    if not rows or len(identities) != len(rows):
        raise ValueError(f"{name}: missing or duplicate source IDs")
    return identities


def epoch_position(row):
    pos = SkyCoord(float(row["ra"]), float(row["dec"]), unit="deg")
    if row["pmra"] and row["pmdec"]:
        interval = EPOCH - float(row["ref_epoch"])
        return pos.spherical_offsets_by(interval*float(row["pmra"])*u.mas,
                                        interval*float(row["pmdec"])*u.mas)
    return pos


def summary(rows):
    offsets = [r["relativeToFaintTraining"] for r in rows]
    if not offsets:
        return {"sources": 0}
    return dict(sources=len(offsets), fractionalMedian=median(offsets),
                fractionalRange=[min(offsets),max(offsets)], negative=sum(v<0 for v in offsets),
                withinFivePercent=sum(abs(v)<=.05 for v in offsets))


def run():
    primary, mirror = catalog("esa.csv"), catalog("gavo.csv")
    if primary.keys() != mirror.keys() or len(primary) != 130:
        raise ValueError("Different query coverage or catalogue source IDs")
    for identity, row in primary.items():
        for key, precision in (("ra",1e-10),("dec",1e-10),("phot_g_mean_mag",1e-6)):
            left, right = row[key], mirror[identity][key]
            if bool(left) != bool(right) or left and abs(float(left)-float(right))>precision:
                raise ValueError(f"{identity}: mirrored {key} differs")
    positions = SkyCoord([epoch_position(r) for r in primary.values()])
    ids = list(primary)
    sample = json.loads(read_pin(PRIOR,PRIOR_SHA))
    assert len(sample["candidates"]) == 24 and sample["sameAmplifier"] == "A"
    results = []
    for row in sample["candidates"]:
        position = SkyCoord(*row["positionDeg"],unit="deg")
        distances = position.separation(positions).arcsec
        near = [(float(d),sid) for d,sid in zip(distances,ids,strict=True) if d<=1]
        entry = {key:row[key] for key in ("rawXY1Based", "positionDeg", "relativeToFaintTraining", "peakFractionOfThreshold")}
        if len(near) != 1:
            results.append(entry|dict(uniqueGaiaMatch=False, matchesWithin1Arcsec=sorted(near),
                                      passesCatalogIsolationScreen=False))
            continue
        distance, identity = near[0]
        ref = primary[identity]
        matched = ids.index(identity)
        neighbor_separations = positions[matched].separation(positions).arcsec
        neighbors = []
        for delta, other_id in zip(neighbor_separations, ids, strict=True):
            if other_id == identity or delta > 2.5:
                continue
            other = primary[other_id]
            ratio = None
            if ref["phot_g_mean_mag"] and other["phot_g_mean_mag"]:
                ratio = 10**(-0.4*(float(other["phot_g_mean_mag"])-float(ref["phot_g_mean_mag"])))
            neighbors.append(dict(sourceId=other_id, separationArcsec=float(delta), gaiaGFluxRatio=ratio))
        neighbors.sort(key=lambda r:r["separationArcsec"])
        unknown = any(r["gaiaGFluxRatio"] is None for r in neighbors)
        total = None if unknown else sum(r["gaiaGFluxRatio"] for r in neighbors)
        screened = (total is not None and total <= .01 and ref["phot_variable_flag"] != "VARIABLE"
                    and ref["duplicated_source"].lower() == "false" and bool(ref["phot_g_mean_mag"]))
        results.append(entry|dict(uniqueGaiaMatch=True, sourceId=identity, separationArcsec=distance,
                                  properMotionApplied=bool(ref["pmra"] and ref["pmdec"]),
                                  photGMeanMag=float(ref["phot_g_mean_mag"]) if ref["phot_g_mean_mag"] else None,
                                  photVariableFlag=ref["phot_variable_flag"],
                                  duplicatedSource=ref["duplicated_source"],
                                  ruwe=float(ref["ruwe"]) if ref["ruwe"] else None,
                                  ipdFracMultiPeak=float(ref["ipd_frac_multi_peak"]) if ref["ipd_frac_multi_peak"] else None,
                                  neighborsWithin2p5Arcsec=neighbors, summedGaiaGNeighborFluxRatio=total,
                                  passesCatalogIsolationScreen=screened))
    unique = [r for r in results if r["uniqueGaiaMatch"]]
    if len({r["sourceId"] for r in unique}) != len(unique):
        raise ValueError("Several N6 peak candidates identify the same Gaia source")
    return dict(schema="BKL046_SMP31_N6_GAIA_CROSSMATCH_V1", sourceReportSha256=PRIOR_SHA,
                catalogSha256=CATALOG_PINS, matchedMirrorRows=len(primary),
                observationEpochJulianYear=EPOCH, matchingRadiusArcsec=1.0,
                neighborRadiusArcsec=2.5, maximumNeighborFluxRatioInGaiaG=.01,
                parallaxApplied=False, gaiaEpochPhotometryUsed=False,
                neighborFluxInN662Quantified=False, absoluteLinearityQualified=False,
                scientificClosure=False, fullSample=summary(results), uniqueMatches=summary(unique),
                screenedSample=summary([r for r in unique if r["passesCatalogIsolationScreen"]]), sources=results)


if __name__ == "__main__":
    path = Path(sys.argv[2])
    report = run()
    with path.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(report,out,indent=2,allow_nan=False)
        out.write("\n")
