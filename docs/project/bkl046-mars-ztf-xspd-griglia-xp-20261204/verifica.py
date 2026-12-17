from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
import xml.etree.ElementTree as ET
from zipfile import ZipFile


PINS = {
    "BKL046-MARS-ZTF-XP-fotometria-v1.zip": "33d9fe78a44b50606f24890d3bb429414a28480441aff1b1ae593e30b2bdff09",
    "BKL046-MARS-DR2-ZTF-r-banda-v1.zip": "2a70a5a7b1cc4093563901f5aabb318ce77c80f956f626b55d615c4cf78bc666",
    "BKL046-MARS-ZTF-SPFC-preflight-v1.zip": "8d6c6ad6de545daf5382f1edd267998b7ece84dfe1f8463993a746193d44d1b3",
}
CURVE_PIN = "88bc5c5e97a7dcf91de3dc56fa9c75c75ea7f58a6e7cf5ff195bbd129a857007"
GAIA_HEADERS_PIN = "08772b9e58d7f59d8a79879229ce1463dae156c267fb3a0ea89a208f6c7a1554"


def exact(raw, pin):
    if sha256(raw).hexdigest() != pin:
        raise ValueError("Archived bytes differ")
    return raw


def bundle(store, name):
    return ZipFile(BytesIO(exact((store / name).read_bytes(), PINS[name])))


def integration_weights(response_wave, response, flux_wave, np, photon=True):
    # Within each union interval, the product of two linear interpolants and
    # wavelength is cubic. Two-point Gauss-Legendre integrates it exactly.
    knots = np.union1d(response_wave, flux_wave)
    knots = knots[(knots >= response_wave[0]) & (knots <= response_wave[-1])]
    midpoint = (knots[:-1] + knots[1:]) / 2
    delta = (knots[1:] - knots[:-1]) / 2
    samples = (midpoint[:, None] + delta[:, None] * np.array([-1, 1]) / np.sqrt(3)).ravel()
    weight = np.repeat(delta, 2) * np.interp(samples, response_wave, response)
    if photon:
        weight *= samples
    return samples, weight


def main(store, runtime, catalog_metadata, output):
    sys.path.insert(0, str(runtime))
    import numpy as np
    from astropy import units as u
    from astropy.io import votable

    headers = json.loads(exact(catalog_metadata.read_bytes(), GAIA_HEADERS_PIN))
    if headers["catalog"] != "GaiaDR3SP" or len(headers["files"]) != 4:
        raise ValueError("Different Gaia database")
    with bundle(store, "BKL046-MARS-DR2-ZTF-r-banda-v1.zip") as z:
        source = exact(z.read("ZTF-r.vot"), "754e2be11327a57dc7c3b04b264fad2209b31e3e2e6fff9789f9459836c13380")
    table = votable.parse_single_table(BytesIO(source))
    params = {item.name: str(item.value) for item in table.params}
    if params["filterID"] != "Palomar/ZTF.r" or params["components"] != "Filter + CCD" or params["DetectorType"] != "1":
        raise ValueError("Response semantics differ")
    wavelength = (np.array(table.array["Wavelength"]) * table.fields[0].unit).to_value(u.nm)
    rel = np.array(table.array["Transmission"], dtype=float)
    rel /= rel.max()
    with bundle(store, "BKL046-MARS-ZTF-SPFC-preflight-v1.zip") as z:
        curve = exact(z.read("curva/BKL046-ZTF-r-v1.xspd"), CURVE_PIN)
    entry, = (node for node in ET.fromstring(curve) if node.tag.endswith("}Filter"))
    if entry.get("channel") != "R" or entry.get("default") is not None:
        raise ValueError("Wrong saved filter settings")
    wave, response = np.array(entry.get("data").split(","), dtype=float).reshape(-1, 2).T
    xp = np.arange(336., 1022., 2.)
    if (wave[0] < xp[0] or wave[-1] > xp[-1] or response[0] != 0 or response[-1] != 0 or
            not np.all(np.diff(wave)>0) or not np.all((response >= 0) & (response <= 1))):
        raise ValueError("XSPD wavelength support or range differs")
    if len(wave) != len(wavelength)+2 or np.max(np.abs(wave[1:-1]-wavelength)) > 1e-8:
        raise ValueError("XSPD wavelength encoding differs")

    models = {
        "xspdExact": integration_weights(wave, response, xp, np),
        "svoExact": integration_weights(wavelength, rel, xp, np),
        "energyInsteadOfPhoton": integration_weights(wave, response, xp, np, photon=False),
    }
    for phase in (0, 1):
        coarse = np.arange(334. + phase, 1024., 2.)
        models[f"responseOn2nmPhase{phase}"] = integration_weights(
            coarse, np.interp(coarse, wave, response, left=0, right=0), xp, np)
    measured = {}
    with bundle(store, "BKL046-MARS-ZTF-XP-fotometria-v1.zip") as z:
        expected = json.loads(z.read("riscontro.json"))
        receipt = json.loads(z.read("gaia/acquisizione.json"))
        for batch in receipt["batches"]:
            raw = exact(z.read("gaia/" + batch["file"]), batch["sha256"])
            table = votable.parse_single_table(BytesIO(raw)).to_table(use_names_over_ids=True)
            observed = set(map(str, table["source_id"]))
            if observed != set(batch["sourceIds"]) or len(table) != len(observed) or observed & measured.keys():
                raise ValueError("Spectrum cohort differs")
            if str(table["flux"].unit) != "W.m**-2.nm**-1":
                raise ValueError("Spectrum units differ")
            for row in table:
                flux = np.ma.asarray(row["flux"], dtype=float).filled(np.nan)
                if flux.shape != xp.shape or not np.isfinite(flux).all():
                    raise ValueError("Invalid sampled spectrum")
                result = {key: float(weight @ np.interp(samples, xp, flux))
                          for key, (samples, weight) in models.items()}
                result["xspdTrapezoid"] = float(np.trapezoid(np.interp(wave, xp, flux) * response * wave, wave))
                if min(result.values()) <= 0:
                    raise ValueError("Nonpositive band integral")
                measured[str(row["source_id"])] = result
    if len(measured) != expected["xpSpectra"]:
        raise ValueError("Expected complete XP spectrum set")
    reports = {}
    for field in ("Orion", "M20"):
        ids = [row["gaiaSource"] for row in expected["results"][field]["records"]]
        base = np.array([measured[key]["xspdExact"] for key in ids])
        checks = {}
        for variant in ("svoExact", "xspdTrapezoid", "responseOn2nmPhase0",
                        "responseOn2nmPhase1", "energyInsteadOfPhoton"):
            ratios = np.array([measured[key][variant] for key in ids]) / base
            centered = 100 * (ratios / np.median(ratios) - 1)
            checks[variant] = dict(p05p50p95RelativeAfterScalarPp=np.quantile(centered, [.05,.5,.95]).tolist(),
                                   maxAbsoluteRelativeAfterScalarPp=float(np.abs(centered).max()))
            if variant != "energyInsteadOfPhoton":
                checks[variant]["maxAbsoluteRawRelativePp"] = float(np.abs(100*(ratios-1)).max())
        reports[field] = dict(spectra=len(ids), alternatives=checks)
    result = dict(schema="BKL046_ZTF_XSPD_GAIA_SAMPLING_CONTRACT_V1", archivePins=PINS, xspdSha256=CURVE_PIN,
                  inputSpectra=len(measured), xspdRangeNm=[float(wave[0]), float(wave[-1])],
                  maxRelativeTransmissionSerializationError=float(np.abs(response[1:-1]-rel).max()),
                  xpRangeNm=[float(xp[0]), float(xp[-1])], fields=reports,
                  nativeSPFCResponseVerified=False, nativeExecutions=0, scientificClosures=0)
    with output.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(result, f, sort_keys=True, indent=2)
        f.write("\n")


if __name__ == "__main__":
    main(*(Path(x) for x in sys.argv[1:]))
