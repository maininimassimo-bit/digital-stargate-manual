import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys


PINS = {
    "astrometry": "0a6f366bb95b9d83526d2a45e63408ca8b286553249a26079adaf7e6259f1aad",
    "previous": "a7f6cf854bd974f6eda3f37efbb3908897f1fdae394b52cab12273452aaeca08",
    "acquisition": "95e4253dd93eca3ab2b8565bd12fe598967cd0e7fa290011bca8438db73fde36",
    "query": "3f43a7276f3f7518e4b197fba31aae9cf0566789227fd0b73861f29fb52efa01",
    "response": "cb345729459e3a437cfc12cf038dc8072c1c04e42cadd94b40279fea78e69dc1",
}


def pinned(path, pin):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != pin:
        raise ValueError(f"Input differs: {path.name}")
    return raw


def main():
    parser = argparse.ArgumentParser()
    for key in ("sources", "packages", "output"):
        parser.add_argument("--" + key, type=Path, required=True)
    args = parser.parse_args()
    sys.path.insert(0, str(args.packages))
    import numpy as np
    from astropy import units as u
    from astropy.io.votable import parse

    astrometry = json.loads(pinned(args.sources / "BKL046-M51-Gaia-riferimento-v1/riscontro.json", PINS["astrometry"]))
    previous = json.loads(pinned(args.sources / "BKL046-Bayer-XP-GAVO-v1/riscontro.json", PINS["previous"]))
    original = args.sources / "BKL046-CFA-Whirlpool-EOS6D-v1/originali"
    receipt = json.loads(pinned(original / "acquisizione.json", PINS["acquisition"]))
    archived_dir = Path(__file__).parent
    frames = astrometry["frames"]
    if len(receipt["samples"]) != len(frames) or len(frames) != 3:
        raise ValueError("M51 capture count changed")
    for sample, frame in zip(receipt["samples"], frames, strict=True):
        if sample["sha256"] != frame["sha256"] or frame["plate"]["status"] != "MATCHED_GAIA_IDENTITIES":
            raise ValueError("Capture and Gaia plate provenance differ")
        pinned(original / sample["file"], sample["sha256"])

    cohorts = [set(frame["plate"]["heldoutIds"]) for frame in frames]
    requested = set.union(*cohorts)
    expected_query = ("SELECT source_id, flux, flux_error FROM gdr3spec.spectra WHERE source_id IN ("
                      + ",".join(map(str, sorted(requested))) + ") ORDER BY source_id")
    query = pinned(archived_dir / "query.adql", PINS["query"]).decode("ascii").strip()
    if expected_query != query:
        raise ValueError("TAP query membership differs")
    prev_ids = {int(row["sourceId"]) for name in ("IC1805", "M8M20") for row in previous[name]["rows"]}
    if requested & prev_ids:
        raise ValueError("A previous Bayer comparison source appears in the independent field")

    vtable = parse(BytesIO(pinned(archived_dir / "gavo.vot", PINS["response"])), verify="exception")
    statuses = [info.value for resource in vtable.resources for info in resource.infos if info.name == "QUERY_STATUS"]
    if statuses != ["OK"]:
        raise ValueError("TAP query did not complete successfully")
    element = vtable.get_first_table()
    table = element.to_table()
    if any(table[key].unit != u.W / (u.m**2 * u.nm) for key in ("flux", "flux_error")):
        raise ValueError("Unexpected flux units")
    wavelengths = [p for p in element.params if p.name == "spectral"]
    wave = np.arange(400, 801, 10)
    if len(wavelengths) != 1 or str(wavelengths[0].unit) != "nm":
        raise ValueError("Missing or unexpected wavelength metadata")
    np.testing.assert_array_equal(wavelengths[0].value, wave)
    ids = list(map(int, table["source_id"]))
    if len(ids) != len(set(ids)) or not set(ids) <= requested:
        raise ValueError("Unexpected Gaia source identifiers")

    flux, uncertainty = (np.ma.asarray(table[key], dtype=float) for key in ("flux", "flux_error"))
    if flux.shape != (len(ids), len(wave)) or uncertainty.shape != flux.shape:
        raise ValueError("Unexpected spectra dimensions")
    valid = ~np.ma.getmaskarray(flux).any(axis=1) & ~np.ma.getmaskarray(uncertainty).any(axis=1)
    valid &= np.isfinite(flux.filled(np.nan)).all(axis=1) & np.isfinite(uncertainty.filled(np.nan)).all(axis=1)
    valid &= (uncertainty.filled(-1) >= 0).all(axis=1)
    bands = []
    for low, high in ((440, 490), (610, 690)):
        select = (low <= wave) & (wave <= high)
        bands.append(np.trapezoid(flux.filled(np.nan)[:, select] * wave[select], wave[select], axis=1))
    eligible = {source for source, ok in zip(ids, valid & (bands[0] > 0) & (bands[1] > 0), strict=True) if ok}
    common = set.intersection(*cohorts)
    report = {
        "schema": "BKL046_M51_GAIA_XP_INDEPENDENT_ACQUISITION_V1",
        "inputPins": PINS,
        "rawSha256": [frame["sha256"] for frame in frames],
        "requested": len(requested),
        "spectraReturned": len(ids),
        "eligibleSpectra": len(eligible),
        "perFrame": [{"astrometricHoldout": len(cohort), "eligibleXP": len(cohort & eligible)} for cohort in cohorts],
        "threeFrameCommonAstrometricHoldout": len(common),
        "threeFrameCommonEligibleXP": len(common & eligible),
        "overlapEarlierFields": len(requested & prev_ids),
        "eligibilityBandsNm": [[440, 490], [610, 690]],
        "rawPhotometryMeasured": False,
        "nativeExecutions": 0,
        "scientificClosures": 0,
    }
    with args.output.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(report, out, indent=2, allow_nan=False)
        out.write("\n")


if __name__ == "__main__":
    main()
