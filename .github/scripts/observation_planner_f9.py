#!/usr/bin/env python3
"""F9 MeteoHub ICON-2I current-night projection builder.

Raw GRIB files live only in a TemporaryDirectory. The durable result is a
sanitised JSON projection; exact site/grid coordinates are never emitted.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import math
import re
import tempfile
import urllib.error
import urllib.request
from decimal import Decimal
from pathlib import Path
from zoneinfo import ZoneInfo

BASE = "https://meteohub.agenziaitaliameteo.it/nwp/ICON-2I_SURFACE_PRESSURE_LEVELS"
VARIABLES = ("CLCT", "T_2M", "TD_2M", "TOT_PREC", "U_10M", "V_10M", "VMAX_10M")
MAX_FILE_BYTES = 250_000_000
MAX_TOTAL_BYTES = 1_500_000_000
SITE_PATH = Path("governance/site-authority/site-records/DSG-SITE-RECORD-MANCIANO-001.approved.json")
F8_PATH = Path("docs/data/observation-planner-f8-current-astronomy-suitability.json")
SUITABILITY_PATH = Path("docs/data/observation-planner-f8-suitability-evidence.json")
TARGET_CATALOG_PATH = Path("docs/data/observation-planner-target-catalog.json")
OUTPUT_PATH = Path("docs/data/observation-planner-f9-current-night.json")
# F9 planning gates: the dome cloud constraint and dew-point rule are planner-only;
# the dew-point margin is intentionally distinct from BKL-032 readiness.
WEATHER_LIMITS = {"cloudCoverPct": 20, "relativeHumidityPct": 90, "precipitationMm": 0,
                  "windSpeedKmh": 15, "windGustKmh": 20, "dewPointMarginC": 3}
MIN_TARGET_ALTITUDE_DEG = 20.0
SUITABILITY_METHOD_ID = "BKL031-F9-SETUP-SUITABILITY@1.0"
SUITABILITY_WEIGHTS = {"framing": 0.45, "filterSignal": 0.30, "imageScaleObjectClass": 0.25}
SUITABILITY_WEIGHT_PERCENT = {"framing": 45, "filterSignal": 30, "imageScaleObjectClass": 25}
PRECIPITATION_NUMERICAL_ZERO_MM = 1e-12
WEATHER_POLICY_ID = "DSG-F9-PLANNER-WEATHER-GATE@1.3"


def weather_policy() -> dict:
    return {"id": WEATHER_POLICY_ID, "limits": WEATHER_LIMITS,
            "cloudLimitRationale": "OWNER_PLANNING_CONSTRAINT_STRICTER_THAN_BKL032_50_PERCENT",
            "authority": "ADVISORY_PLANNING_ONLY",
            "precipitationNumericalZeroMm": PRECIPITATION_NUMERICAL_ZERO_MM}


def normalize_precipitation(weather: dict) -> dict:
    """Advisory numerical floor, never blanket clipping to GRIB packingError."""
    result = dict(weather)
    value = result.get("precipitationMm")
    if isinstance(value, (int, float)) and not isinstance(value, bool) and 0 < value <= PRECIPITATION_NUMERICAL_ZERO_MM:
        result["precipitationNumericalTraceMm"] = value
        result["precipitationMm"] = 0.0
    return result


class ContractError(RuntimeError):
    pass


def aggregate_suitability_score(components: dict) -> float:
    """Compute one-decimal suitability using exact, cross-language ties-to-even."""
    component_tenths = {name: int(Decimal(str(components[name])) * 10) for name in SUITABILITY_WEIGHT_PERCENT}
    numerator = sum(SUITABILITY_WEIGHT_PERCENT[name] * component_tenths[name] for name in SUITABILITY_WEIGHT_PERCENT)
    quotient, remainder = divmod(numerator, 100)
    if remainder > 50 or (remainder == 50 and quotient % 2 == 1):
        quotient += 1
    return quotient / 10


def utc(value: dt.datetime) -> str:
    return value.astimezone(dt.timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def get_text(url: str) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": "Digital-StarGate-F9/1.0 (+github.com/maininimassimo-bit/digital-stargate-manual)"})
    with urllib.request.urlopen(req, timeout=30) as response:
        if response.status != 200:
            raise ContractError(f"HTTP_{response.status}")
        return response.read(1_000_000).decode("utf-8")


def discover_run(now: dt.datetime) -> str:
    runs = sorted(set(re.findall(r'href="(\d{10})/"', get_text(BASE + "/"))))
    eligible = []
    for run in runs:
        instant = dt.datetime.strptime(run, "%Y%m%d%H").replace(tzinfo=dt.timezone.utc)
        age = (now - instant).total_seconds() / 3600
        if 0 <= age <= 18:
            eligible.append(run)
    if not eligible:
        raise ContractError("NO_FRESH_ICON2I_RUN")
    return eligible[-1]


def discover_file(run: str, variable: str) -> str:
    try:
        listing = get_text(f"{BASE}/{run}/{variable}/")
    except urllib.error.HTTPError as exc:
        raise ContractError(
            f"VARIABLE_LISTING_HTTP:{run}:{variable}:{exc.code}"
        ) from None
    files = sorted(set(re.findall(r'href=\"([^\"]+\.grib)\"', listing)))
    if len(files) != 1:
        raise ContractError(f"VARIABLE_FILE_NOT_UNIQUE:{run}:{variable}")
    return files[0]


def download(url: str, destination: Path) -> tuple[int, str]:
    req = urllib.request.Request(url, headers={"User-Agent": "Digital-StarGate-F9/1.0 (+github.com/maininimassimo-bit/digital-stargate-manual)"})
    size = 0
    digest = hashlib.sha256()
    with urllib.request.urlopen(req, timeout=180) as response, destination.open("xb") as out:
        if response.status != 200 or response.headers.get_content_type() != "application/octet-stream":
            raise ContractError("INVALID_GRIB_RESPONSE")
        while chunk := response.read(1024 * 1024):
            size += len(chunk)
            if size > MAX_FILE_BYTES:
                raise ContractError("GRIB_FILE_BOUND_EXCEEDED")
            digest.update(chunk)
            out.write(chunk)
    return size, digest.hexdigest()


def read_series(path: Path, latitude: float, longitude: float,
                precipitation_errors: dict | None = None) -> tuple[dict[dt.datetime, float], str]:
    from eccodes import codes_get, codes_get_long, codes_grib_find_nearest, codes_grib_new_from_file, codes_release
    result: dict[dt.datetime, float] = {}
    unit = ""
    accumulator_identity = None
    with path.open("rb") as stream:
        while True:
            gid = codes_grib_new_from_file(stream)
            if gid is None:
                break
            try:
                valid_date = int(codes_get(gid, "validityDate"))
                valid_time = int(codes_get(gid, "validityTime"))
                unit = str(codes_get(gid, "units"))
                nearest = codes_grib_find_nearest(gid, latitude, longitude)[0]
                value = float(nearest["value"])
                if not math.isfinite(value):
                    raise ContractError("NON_FINITE_GRIB_VALUE")
                instant = dt.datetime.strptime(f"{valid_date:08d}{valid_time:04d}", "%Y%m%d%H%M").replace(tzinfo=dt.timezone.utc)
                if instant in result:
                    raise ContractError("DUPLICATE_GRIB_VALID_TIME")
                if precipitation_errors is not None:
                    # Compare only one accumulation origin, grid and nearest point.
                    # Identity stays in memory; protected grid coordinates are never published.
                    identity = (codes_get(gid, "dataDate"), codes_get(gid, "dataTime"),
                                codes_get_long(gid, "startStep"), codes_get(gid, "md5GridSection"), nearest["index"])
                    error = float(codes_get(gid, "packingError"))
                    if (unit != "kg m**-2" or codes_get(gid, "stepType") != "accum"
                            or identity[2] != 0 or (accumulator_identity is not None and identity != accumulator_identity)
                            or not math.isfinite(error) or error < 0 or value < 0):
                        raise ContractError("PRECIPITATION_ACCUMULATOR_METADATA_INVALID")
                    accumulator_identity = identity
                    precipitation_errors[instant] = error
                result[instant] = value
            finally:
                codes_release(gid)
    if not result:
        raise ContractError("EMPTY_GRIB_SERIES")
    return result, unit


def rh_from_temperature(temp_c: float, dew_c: float) -> float:
    a, b = 17.625, 243.04
    return max(0.0, min(100.0, 100 * math.exp(a * dew_c / (b + dew_c) - a * temp_c / (b + temp_c))))


def weather_rows(series: dict[str, dict[dt.datetime, float]],
                 precipitation_errors: dict | None = None) -> dict[dt.datetime, dict]:
    common = sorted(set.intersection(*(set(values) for values in series.values())))
    if len(common) < 24:
        raise ContractError("INCOMPLETE_VARIABLE_INTERSECTION")
    totals = series["TOT_PREC"]

    def packing_error(t):
        if precipitation_errors is None:
            return None
        value = precipitation_errors.get(t)
        if not isinstance(value, (int, float)) or not math.isfinite(value) or value < 0:
            raise ContractError("PRECIPITATION_PACKING_ERROR_UNAVAILABLE")
        return value

    def checked_delta(t, previous):
        delta = totals[t] - totals[previous]
        error, previous_error = packing_error(t), packing_error(previous)
        if delta < 0 and (error is None or previous_error is None or -delta > previous_error + error):
            raise ContractError("PRECIPITATION_ACCUMULATOR_REGRESSION")
        return delta

    rows = {}
    for index, instant in enumerate(common):
        t = series["T_2M"][instant] - 273.15
        td = series["TD_2M"][instant] - 273.15
        previous = instant - dt.timedelta(hours=1)
        if index and common[index-1] != previous:
            # Preserve the original cross-gap regression check, never use its
            # multi-hour difference as the current hour's rainfall.
            checked_delta(instant, common[index-1])
        if previous in totals:
            delta = checked_delta(instant, previous)
            uncertain = delta < 0
            precipitation = max(0.0, delta)
        else:
            packing_error(instant)
            uncertain = True
            precipitation = 0.0  # Existing indeterminate placeholder, excluded by weather_gate.
        u, v = series["U_10M"][instant], series["V_10M"][instant]
        rows[instant] = {
            "temperatureC": round(t, 2),
            "dewPointC": round(td, 2),
            "cloudCoverPct": round(max(0.0, min(100.0, series["CLCT"][instant])), 1),
            "relativeHumidityPct": round(rh_from_temperature(t, td), 1),
            # Preserve rain above the explicitly versioned numerical floor.
            "precipitationMm": precipitation,
            "windSpeedKmh": round(math.hypot(u, v) * 3.6, 1),
            "windGustKmh": round(max(0.0, series["VMAX_10M"][instant]) * 3.6, 1),
        }
        if uncertain:
            rows[instant]["precipitationUncertain"] = True
        rows[instant] = normalize_precipitation(rows[instant])
    return rows


def weather_gate(weather: dict) -> tuple[bool, list[str]]:
    """Return a fail-closed, planning-only hourly weather eligibility decision."""
    fields = ("temperatureC", "dewPointC", "cloudCoverPct", "relativeHumidityPct", "precipitationMm", "windSpeedKmh", "windGustKmh")
    if any(not isinstance(weather.get(key), (int, float)) or not math.isfinite(weather[key]) for key in fields):
        return False, ["METEO_INCOMPLETO"]
    reasons = []
    if "precipitationUncertain" in weather and weather["precipitationUncertain"] is not False:
        reasons.append("PRECIPITAZIONE_NON_DETERMINABILE")
    if weather["cloudCoverPct"] > WEATHER_LIMITS["cloudCoverPct"]: reasons.append("NUVOLOSITA_SOPRA_20_PERCENTO")
    if weather["relativeHumidityPct"] > WEATHER_LIMITS["relativeHumidityPct"]: reasons.append("UMIDITA_SOPRA_90_PERCENTO")
    if weather["precipitationMm"] > WEATHER_LIMITS["precipitationMm"]: reasons.append("PIOGGIA_PRESENTE")
    if weather["windSpeedKmh"] > WEATHER_LIMITS["windSpeedKmh"]: reasons.append("VENTO_SOPRA_15_KMH")
    if weather["windGustKmh"] > WEATHER_LIMITS["windGustKmh"]: reasons.append("RAFFICHE_SOPRA_20_KMH")
    dew_point_margin = round(weather["temperatureC"] - weather["dewPointC"], 2)
    if dew_point_margin <= WEATHER_LIMITS["dewPointMarginC"]: reasons.append("MARGINE_DEWPOINT_MINORE_O_UGUALE_A_3_C")
    return not reasons, reasons


def altaz(ra_deg: float, dec_deg: float, jd: float, latitude: float, longitude: float) -> tuple[float, float]:
    t = (jd - 2451545.0) / 36525.0
    gmst = (280.46061837 + 360.98564736629 * (jd - 2451545.0) + 0.000387933 * t * t - t * t * t / 38710000) % 360
    ha = math.radians((gmst + longitude - ra_deg) % 360)
    dec, lat = math.radians(dec_deg), math.radians(latitude)
    altitude = math.asin(math.sin(lat) * math.sin(dec) + math.cos(lat) * math.cos(dec) * math.cos(ha))
    azimuth = math.atan2(-math.sin(ha), math.tan(dec) * math.cos(lat) - math.sin(lat) * math.cos(ha))
    return math.degrees(altitude), math.degrees(azimuth) % 360


def angular_separation(ra1: float, dec1: float, ra2: float, dec2: float) -> float:
    r1, r2, d1, d2 = map(math.radians, (ra1, ra2, dec1, dec2))
    cosine = math.sin(d1) * math.sin(d2) + math.cos(d1) * math.cos(d2) * math.cos(r1 - r2)
    return math.degrees(math.acos(max(-1.0, min(1.0, cosine))))


def illuminated_fraction(sun_ra: float, sun_dec: float, moon_ra: float, moon_dec: float) -> float:
    """Return the geocentric lunar illuminated fraction from one ephemeris solution."""
    elongation = math.radians(angular_separation(sun_ra, sun_dec, moon_ra, moon_dec))
    return (1 - math.cos(elongation)) / 2


def astronomy(instant: dt.datetime, latitude: float, longitude: float, elevation: float, targets: list[dict]) -> dict:
    import swisseph as swe
    hour = instant.hour + instant.minute / 60 + instant.second / 3600
    jd = swe.julday(instant.year, instant.month, instant.day, hour, swe.GREG_CAL)
    # Explicit Moshier mode prevents Swiss Ephemeris from silently switching
    # between external ephemeris files and its bundled local implementation.
    flags = swe.FLG_MOSEPH | swe.FLG_EQUATORIAL
    sun = swe.calc_ut(jd, swe.SUN, flags)[0]
    moon = swe.calc_ut(jd, swe.MOON, flags)[0]
    geopos = (longitude, latitude, elevation)
    sun_az_south, sun_alt, _ = swe.azalt(jd, swe.EQU2HOR, geopos, 0, 0, sun[:3])
    moon_az_south, moon_alt, _ = swe.azalt(jd, swe.EQU2HOR, geopos, 0, 0, moon[:3])
    illumination = illuminated_fraction(sun[0], sun[1], moon[0], moon[1])
    facts = {"solarAltitudeDeg": round(sun_alt, 2), "moonAltitudeDeg": round(moon_alt, 2),
             "moonAzimuthDeg": round((moon_az_south + 180) % 360, 2), "moonIlluminatedFraction": round(illumination, 3), "targets": {}}
    for target in targets:
        altitude, azimuth = altaz(target["raDegJ2000"], target["decDegJ2000"], jd, latitude, longitude)
        facts["targets"][target["targetKey"]] = {"altitudeDeg": round(altitude, 2), "azimuthDeg": round(azimuth, 2),
            "moonSeparationDeg": round(angular_separation(target["raDegJ2000"], target["decDegJ2000"], moon[0], moon[1]), 2)}
    return facts


def factors(weather: dict, astro: dict) -> tuple[float, float]:
    darkness = max(0.0, min(1.0, -astro["solarAltitudeDeg"] / 18.0))
    altitude = max(0.0, min(1.0, astro["altitudeDeg"] / 60.0))
    lunar = lunar_suitability_factor(astro["moonAltitudeDeg"], astro["moonIlluminatedFraction"], astro["moonSeparationDeg"])
    astronomy_factor = 0.55 * altitude + 0.25 * lunar + 0.20 * darkness
    weather_factor = (0.55 * (1 - weather["cloudCoverPct"] / 100) + 0.20 * (1 if weather["precipitationMm"] == 0 else 0)
                      + 0.15 * (1 - weather["relativeHumidityPct"] / 100) + 0.10 * max(0, 1 - weather["windSpeedKmh"] / 40))
    return round(astronomy_factor, 4), round(weather_factor, 4)


def lunar_suitability_factor(moon_altitude_deg: float, illuminated_fraction: float, separation_deg: float) -> float:
    """0..1 lunar factor; bright, high and nearby Moon lowers suitability."""
    illumination = max(0.0, min(1.0, float(illuminated_fraction)))
    altitude = max(0.0, min(90.0, float(moon_altitude_deg)))
    separation = max(0.0, min(180.0, float(separation_deg)))
    above_horizon_factor = math.sin(math.radians(altitude))
    proximity_factor = max(0.0, 1.0 - separation / 90.0)
    interference = illumination * above_horizon_factor * proximity_factor
    return round(1.0 - interference, 4)


def candidate_case(setup: dict, target: dict) -> dict:
    """Bounded advisory suitability for a public catalog candidate."""
    short_fov_arcmin = min(setup["fovDeg"].values()) * 60
    extent = float(target["angularSizeEquivalentArcmin"])
    ratio = extent / short_fov_arcmin
    framing = round(max(20.0, min(100.0, 100.0 - max(0.0, ratio - 0.7) * 55)), 1)
    emission_filters = [item for item in setup["filterFamilies"] if "SHO" in item or "Extreme" in item]
    broadband_filters = [item for item in setup["filterFamilies"] if item not in emission_filters]
    if target["preferredSignalFamily"] == "EMISSION_LINE":
        matching_filters = emission_filters
    else:
        matching_filters = broadband_filters
    matching = bool(matching_filters)
    filter_signal = 95.0 if matching else 75.0
    filter_used = matching_filters[0] if matching else setup["filterFamilies"][0]
    scale = 92.0 if extent >= 30 and setup["effectiveFocalLengthMm"] <= 800 else (88.0 if extent < 30 else 72.0)
    aggregate = aggregate_suitability_score({"framing": framing, "filterSignal": filter_signal,
                                             "imageScaleObjectClass": scale})
    reasons = ["CATALOG_COORDINATES_PUBLICLY_GOVERNED", "SUITABILITY_IS_ADVISORY_DERIVED"]
    reasons.append("TARGET_NOT_PRESENT_IN_IMPORTED_SESSION_HISTORY" if target["acquisitionState"] == "NOT_YET_ACQUIRED"
                   else "TARGET_PRESENT_IN_IMPORTED_SESSION_HISTORY")
    reasons.append("FILTER_SIGNAL_FAMILY_MATCH" if matching else "FILTER_SIGNAL_FAMILY_PARTIAL_MATCH")
    reasons.append("TARGET_EXTENT_FITS_DECLARED_FOV" if ratio <= 1.0 else "TARGET_EXTENT_EXCEEDS_DECLARED_SHORT_FOV")
    return {"setupId": setup["setupId"], "targetKey": target["targetKey"],
            "inputs": {"framingRatioToShortFov": round(ratio, 3), "imageScaleArcsecPx": setup["imageScaleArcsecPx"],
                        "filterFamilyUsedForAssessment": filter_used, "targetSignalFamily": target["preferredSignalFamily"]},
            "components": {"framing": framing, "filterSignal": filter_signal, "imageScaleObjectClass": scale},
            "aggregateScore": aggregate, "reasonCodes": reasons}


def rank_targets(hourly: list[dict], setups: list[dict], targets: list[dict], cases: list[dict]) -> list[dict]:
    """Build explainable two-hour target windows from a sanitised hourly projection."""
    case_map = {(case["setupId"], case["targetKey"]): case for case in cases}
    rankings = []
    for setup in setups:
        ranked = []
        for target in targets:
            case = case_map[(setup["setupId"], target["targetKey"])]
            windows = []
            for first, second in zip(hourly, hourly[1:]):
                a = first["targets"][target["targetKey"]]
                b = second["targets"][target["targetKey"]]
                if not weather_gate(first["weather"])[0] or not weather_gate(second["weather"])[0]:
                    continue
                if (first["solarAltitudeDeg"] > -18 or second["solarAltitudeDeg"] > -18
                        or a["altitudeDeg"] < MIN_TARGET_ALTITUDE_DEG or b["altitudeDeg"] < MIN_TARGET_ALTITUDE_DEG):
                    continue
                score = 100 * (0.6 * ((a["astronomyFactor"] + b["astronomyFactor"]) / 2)
                               + 0.3 * ((a["weatherFactor"] + b["weatherFactor"]) / 2)
                               + 0.1 * case["aggregateScore"] / 100)
                windows.append({"fromUtc": first["validAtUtc"],
                                "toUtcExclusive": utc(dt.datetime.fromisoformat(second["validAtUtc"].replace("Z", "+00:00")) + dt.timedelta(hours=1)),
                                "advisoryScore": round(score, 1),
                                "meanAltitudeDeg": round((a["altitudeDeg"] + b["altitudeDeg"]) / 2, 1),
                                "meanCloudCoverPct": round((first["weather"]["cloudCoverPct"] + second["weather"]["cloudCoverPct"]) / 2, 1),
                                "meanMoonAltitudeDeg": round((first["moonAltitudeDeg"] + second["moonAltitudeDeg"]) / 2, 1),
                                "meanMoonIlluminatedFraction": round((first["moonIlluminatedFraction"] + second["moonIlluminatedFraction"]) / 2, 3),
                                "meanMoonSeparationDeg": round((a["moonSeparationDeg"] + b["moonSeparationDeg"]) / 2, 1),
                                "lunarPenaltyPct": round(100 * (1 - (a["lunarSuitabilityFactor"] + b["lunarSuitabilityFactor"]) / 2), 1)})
            windows.sort(key=lambda item: (-item["advisoryScore"], item["fromUtc"]))
            ranked.append({"targetKey": target["targetKey"], "targetName": target["targetName"],
                           "acquisitionState": target["acquisitionState"],
                           "setupSuitabilityScore": case["aggregateScore"],
                           "eligibleTwoHourWindowCount": len(windows), "bestWindows": windows[:3]})
        ranked.sort(key=lambda item: (-(item["bestWindows"][0]["advisoryScore"] if item["bestWindows"] else -1),
                                      -item["eligibleTwoHourWindowCount"], -item["setupSuitabilityScore"], item["targetKey"]))
        rankings.append({"setupId": setup["setupId"], "targets": ranked})
    return rankings


def night_start(now: dt.datetime, timezone: str = "Europe/Rome") -> dt.datetime:
    local = now.astimezone(ZoneInfo(timezone))
    night_date = local.date() if local.hour >= 6 else local.date() - dt.timedelta(days=1)
    return dt.datetime.combine(night_date, dt.time(15), tzinfo=dt.timezone.utc)


def reusable_projection(projection: dict, run: str, now: dt.datetime) -> bool:
    """Skip heavy GRIB downloads only for the same valid run and observing night."""
    try:
        validate_projection(projection, now)
        expected_run = dt.datetime.strptime(run, "%Y%m%d%H").replace(tzinfo=dt.timezone.utc)
        return (projection["forecast"]["runInitialisationUtc"] == utc(expected_run)
                and projection["nightWindow"]["fromUtc"] == utc(night_start(now)))
    except (ContractError, KeyError, ValueError, TypeError):
        return False


def normalize_existing_projection(data: dict, now: dt.datetime) -> dict:
    """Re-derive public data without claiming a new provider retrieval."""
    import copy
    result = copy.deepcopy(data)
    legacy = {"id": "DSG-F9-PLANNER-WEATHER-GATE@1.2", "limits": WEATHER_LIMITS,
              "cloudLimitRationale": "OWNER_PLANNING_CONSTRAINT_STRICTER_THAN_BKL032_50_PERCENT",
              "authority": "ADVISORY_PLANNING_ONLY"}
    if result.get("weatherPolicy") not in (legacy, weather_policy()):
        raise ContractError("NORMALIZATION_SOURCE_POLICY")
    result["weatherPolicy"] = weather_policy()
    for row in result.get("hourly", []):
        row["weather"] = normalize_precipitation(row["weather"])
        for target in row["targets"].values():
            _, target["weatherFactor"] = factors(row["weather"], {**row, **target})
    result["rankings"] = rank_targets(result["hourly"], result["setupProfiles"],
                                     result["targetProfiles"], result["suitabilityEvidence"]["cases"])
    validate_projection(result, now)
    return result


def night_instants(start: dt.datetime) -> list[dt.datetime]:
    return [start + dt.timedelta(hours=i) for i in range(16)]


def build_projection(now: dt.datetime, run: str, retrieval: dt.datetime, weather: dict, files: list[dict], site: dict, f8: dict, suitability: dict) -> dict:
    run_time = dt.datetime.strptime(run, "%Y%m%d%H").replace(tzinfo=dt.timezone.utc)
    age = (retrieval - run_time).total_seconds() / 3600
    if age < 0 or age > 18:
        raise ContractError("STALE_RUN")
    geo = site["sitePayload"]["geodesy"]
    # Preserve the governed early-morning/current-night convention.
    start = night_start(now, site["sitePayload"]["timezoneIana"])
    instants = night_instants(start)
    if any(i not in weather for i in instants):
        raise ContractError("CURRENT_NIGHT_NOT_COVERED")
    catalog = json.loads(TARGET_CATALOG_PATH.read_text(encoding="utf-8"))
    history_keys = {item["targetKey"] for item in f8["targetProfiles"]}
    targets = [dict(item, acquisitionState="ACQUIRED_HISTORY") for item in f8["targetProfiles"]]
    targets.extend(dict(item, acquisitionState="NOT_YET_ACQUIRED") for item in catalog["targets"] if item["targetKey"] not in history_keys)
    rows = []
    for instant in instants:
        a = astronomy(instant, geo["latitudeDeg"], geo["longitudeDeg"], geo["elevationM"], targets)
        target_rows = {}
        for target in targets:
            values = a["targets"][target["targetKey"]]
            astro_values = {**values, "solarAltitudeDeg": a["solarAltitudeDeg"],
                            "moonAltitudeDeg": a["moonAltitudeDeg"],
                            "moonIlluminatedFraction": a["moonIlluminatedFraction"]}
            af, wf = factors(weather[instant], astro_values)
            lunar_factor = lunar_suitability_factor(a["moonAltitudeDeg"], a["moonIlluminatedFraction"], values["moonSeparationDeg"])
            target_rows[target["targetKey"]] = {**values, "astronomyFactor": af, "weatherFactor": wf,
                                                 "lunarSuitabilityFactor": lunar_factor}
        rows.append({"validAtUtc": utc(instant), "solarAltitudeDeg": a["solarAltitudeDeg"], "moonAltitudeDeg": a["moonAltitudeDeg"],
                     "moonIlluminatedFraction": a["moonIlluminatedFraction"], "weather": weather[instant], "targets": target_rows})
    # Use one current F9 suitability method for every setup-target pair so
    # catalog and historical targets remain directly comparable in ranking.
    case_map = {(setup["setupId"], target["targetKey"]): candidate_case(setup, target)
                for setup in f8["setupProfiles"] for target in targets}
    provenance = list(suitability["catalogProvenance"])
    provenance.extend({"targetKey": item["targetKey"], "sourceAuthority": item["catalogEvidence"], "sourceIdentifier": item["targetName"], "fact": "PUBLIC_CATALOG_COORDINATE_AND_EXTENT"} for item in catalog["targets"])
    suitability_public = {"methodId": SUITABILITY_METHOD_ID, "componentWeights": SUITABILITY_WEIGHTS,
                          "componentSemantics": {
                              "framing": "0..100 heuristic from target angular extent versus setup short FOV side",
                              "filterSignal": "0..100 heuristic match between target signal family and available filter family",
                              "imageScaleObjectClass": "0..100 heuristic from target angular extent/class and governed setup scale/focal length; not a calibrated optical model"},
                          "sourceMethodRef": suitability["methodId"], "catalogProvenance": provenance,
                          "sourceBindings": {**suitability["sourceBindings"], "targetCatalog": str(TARGET_CATALOG_PATH).replace("\\", "/")}, "cases": []}
    for case in case_map.values():
        suitability_public["cases"].append({"setupId": case["setupId"], "targetKey": case["targetKey"], "inputs": case["inputs"],
                                             "components": case["components"], "aggregateScore": case["aggregateScore"], "reasonCodes": case["reasonCodes"]})
    rankings = rank_targets(rows, f8["setupProfiles"], targets, list(case_map.values()))
    return {"schemaVersion": "1.0", "projectionType": "BKL031_F9_REPEATABLE_CURRENT_NIGHT", "generatedAtUtc": utc(retrieval),
            "environment": "EVALUATION", "authority": "NONE", "consumerMode": "READ_ONLY",
            "site": {"publicLabel": site["sitePayload"]["publicationPolicy"]["siteLabelGeneralized"], "timezoneIana": site["sitePayload"]["timezoneIana"], "coordinateDisclosure": "PROHIBITED"},
            "forecast": {"providerId": "METEOHUB", "upstreamAuthorityId": "ITALIAMETEO_ARPAE", "modelId": "ICON_2I", "runInitialisationUtc": utc(run_time),
                         "retrievedAtUtc": utc(retrieval), "runAgeHoursAtRetrieval": round(age, 6), "freshnessState": "FRESH", "sourceFiles": files},
            "nightWindow": {"fromUtc": utc(instants[0]), "toUtcExclusive": utc(instants[-1] + dt.timedelta(hours=1))},
            "method": {"id": "BKL031-F9-SWISSEPH-MOSHIER-SIDEREAL@1.2", "ephemerisMode": "EXPLICIT_MOSEPH_NO_FALLBACK", "scoreWeights": f8["method"]["scoreWeights"], "displayFilter": "solarAltitudeDeg <= -18 and targetAltitudeDeg >= 20", "minimumTargetAltitudeDeg": MIN_TARGET_ALTITUDE_DEG,
                        "lunarFactor": "1 - illuminatedFraction * max(0,sin(radians(clamp(moonAltitudeDeg,0,90)))) * max(0,1-separationDeg/90)"},
            "weatherPolicy": weather_policy(),
            "setupProfiles": f8["setupProfiles"], "targetProfiles": targets, "targetCatalog": {"catalogId": catalog["catalogId"], "catalogCompleteness": catalog["catalogCompleteness"], "candidateCount": len(catalog["targets"])}, "suitabilityEvidence": suitability_public, "hourly": rows, "rankings": rankings,
            "boundaries": {"recurringTraffic": True, "monetaryBudgetEur": 0, "rawGribRetention": "NONE_EPHEMERAL_ONLY",
                           "readinessAuthority": False, "automaticTargetSelection": False, "schedulingAuthority": False, "actionAuthority": "NONE", "commandAuthority": "NONE",
                           "safetyAuthority": "LOCAL_PHYSICAL_INTERLOCKS", "protectedCoordinatesPublished": False},
            "attribution": {"source": "Agenzia ItaliaMeteo / ARPAE ICON-2I via MeteoHub", "license": "CC BY 4.0", "licenseUrl": "https://creativecommons.org/licenses/by/4.0/"}}


def validate_projection(data: dict, now: dt.datetime | None = None) -> None:
    if (data.get("schemaVersion") != "1.0" or data.get("projectionType") != "BKL031_F9_REPEATABLE_CURRENT_NIGHT"
            or data.get("environment") != "EVALUATION" or data.get("authority") != "NONE" or data.get("consumerMode") != "READ_ONLY"):
        raise ContractError("IDENTITY_OR_AUTHORITY")
    forecast = data.get("forecast", {})
    if (forecast.get("providerId") != "METEOHUB" or forecast.get("upstreamAuthorityId") != "ITALIAMETEO_ARPAE"
            or forecast.get("modelId") != "ICON_2I" or forecast.get("freshnessState") != "FRESH"):
        raise ContractError("FORECAST_LINEAGE")
    boundary = data.get("boundaries", {})
    expected = {"recurringTraffic": True, "monetaryBudgetEur": 0, "rawGribRetention": "NONE_EPHEMERAL_ONLY", "readinessAuthority": False,
                "automaticTargetSelection": False, "schedulingAuthority": False, "actionAuthority": "NONE", "commandAuthority": "NONE", "safetyAuthority": "LOCAL_PHYSICAL_INTERLOCKS", "protectedCoordinatesPublished": False}
    if any(boundary.get(k) != v for k, v in expected.items()):
        raise ContractError("BOUNDARY")
    raw = json.dumps(data).lower()
    for key in ("latitudedeg", "longitudedeg", "elevationm", "gridlatitude", "gridlongitude"):
        if key in raw:
            raise ContractError("PROTECTED_COORDINATE_KEY")
    if data.get("site", {}).get("coordinateDisclosure") != "PROHIBITED" or not data["site"].get("publicLabel"):
        raise ContractError("SITE_PUBLICATION_POLICY")
    source_files = forecast.get("sourceFiles", [])
    if ({item.get("variable") for item in source_files} != set(VARIABLES) or len(source_files) != len(VARIABLES)
            or any(not re.fullmatch(r"[0-9a-f]{64}", str(item.get("sha256", ""))) for item in source_files)
            or any(not isinstance(item.get("byteLength"), int) or not 0 < item["byteLength"] <= MAX_FILE_BYTES or not item.get("unit") for item in source_files)
            or sum(item["byteLength"] for item in source_files) > MAX_TOTAL_BYTES):
        raise ContractError("SOURCE_FILE_EVIDENCE")
    try:
        run = dt.datetime.fromisoformat(forecast["runInitialisationUtc"].replace("Z", "+00:00"))
        retrieved = dt.datetime.fromisoformat(forecast["retrievedAtUtc"].replace("Z", "+00:00"))
        generated = dt.datetime.fromisoformat(data["generatedAtUtc"].replace("Z", "+00:00"))
    except (KeyError, TypeError, ValueError) as exc:
        raise ContractError("FORECAST_TIMESTAMPS") from exc
    age = (retrieved - run).total_seconds() / 3600
    # Public timestamps are serialized to whole seconds; allow the resulting
    # sub-second quantization while retaining the strict 18-hour freshness cap.
    if not 0 <= age <= 18 or generated != retrieved or abs(float(forecast.get("runAgeHoursAtRetrieval", -1)) - age) > (1 / 3600):
        raise ContractError("FORECAST_FRESHNESS_EVIDENCE")
    method = data.get("method", {})
    expected_score_weights = {"astronomy": 0.6, "weather": 0.3, "setupSuitability": 0.1}
    if (method.get("id") != "BKL031-F9-SWISSEPH-MOSHIER-SIDEREAL@1.2"
            or method.get("ephemerisMode") != "EXPLICIT_MOSEPH_NO_FALLBACK"
            or method.get("minimumTargetAltitudeDeg") != MIN_TARGET_ALTITUDE_DEG
            or method.get("displayFilter") != "solarAltitudeDeg <= -18 and targetAltitudeDeg >= 20"
            or method.get("lunarFactor") != "1 - illuminatedFraction * max(0,sin(radians(clamp(moonAltitudeDeg,0,90)))) * max(0,1-separationDeg/90)"
            or method.get("scoreWeights") != expected_score_weights):
        raise ContractError("ASTRONOMY_METHOD")
    expected_policy = weather_policy()
    if data.get("weatherPolicy") != expected_policy:
        raise ContractError("WEATHER_POLICY")
    if data.get("attribution", {}).get("license") != "CC BY 4.0":
        raise ContractError("ATTRIBUTION")
    suitability = data.get("suitabilityEvidence", {})
    weights = suitability.get("componentWeights", {})
    if suitability.get("methodId") != SUITABILITY_METHOD_ID or weights != SUITABILITY_WEIGHTS or set(weights) != {"framing", "filterSignal", "imageScaleObjectClass"} or abs(sum(float(v) for v in weights.values()) - 1) > 0.000001:
        raise ContractError("SUITABILITY_METHOD")
    hourly, rankings = data.get("hourly", []), data.get("rankings", [])
    if len(hourly) != 16 or not rankings:
        raise ContractError("INCOMPLETE_PROJECTION")
    try:
        instants = [dt.datetime.fromisoformat(row["validAtUtc"].replace("Z", "+00:00")) for row in hourly]
    except (KeyError, TypeError, ValueError) as exc:
        raise ContractError("HOURLY_TIMESTAMPS") from exc
    if any(b - a != dt.timedelta(hours=1) for a, b in zip(instants, instants[1:])):
        raise ContractError("NON_CONTIGUOUS_HOURLY")
    window = data.get("nightWindow", {})
    if window.get("fromUtc") != utc(instants[0]) or window.get("toUtcExclusive") != utc(instants[-1] + dt.timedelta(hours=1)):
        raise ContractError("NIGHT_WINDOW")
    target_keys = {item.get("targetKey") for item in data.get("targetProfiles", [])}
    setup_ids = {item.get("setupId") for item in data.get("setupProfiles", [])}
    if None in target_keys or None in setup_ids or not target_keys or not setup_ids or {item.get("setupId") for item in rankings} != setup_ids:
        raise ContractError("PROFILE_BINDING")
    for row in hourly:
        weather = row.get("weather", {})
        if any(isinstance(weather.get(key), bool) or not isinstance(weather.get(key), (int, float))
               or not math.isfinite(weather[key]) for key in
               ("temperatureC", "dewPointC", "cloudCoverPct", "relativeHumidityPct", "precipitationMm", "windSpeedKmh", "windGustKmh")):
            raise ContractError("HOURLY_WEATHER_NON_FINITE")
        value = weather.get("precipitationMm")
        trace = weather.get("precipitationNumericalTraceMm")
        if (isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value)
                or 0 < value <= PRECIPITATION_NUMERICAL_ZERO_MM
                or (trace is not None and (isinstance(trace, bool) or not isinstance(trace, (int, float))
                    or not math.isfinite(trace) or not 0 < trace <= PRECIPITATION_NUMERICAL_ZERO_MM or value != 0))):
            raise ContractError("PRECIPITATION_NORMALIZATION")
        if (not isinstance(row.get("solarAltitudeDeg"), (int, float)) or not -90 <= row["solarAltitudeDeg"] <= 90
                or not isinstance(row.get("moonAltitudeDeg"), (int, float)) or not -90 <= row["moonAltitudeDeg"] <= 90
                or not isinstance(row.get("moonIlluminatedFraction"), (int, float)) or not 0 <= row["moonIlluminatedFraction"] <= 1):
            raise ContractError("ASTRONOMY_VALUES")
        if (not 0 <= weather.get("cloudCoverPct", -1) <= 100 or not 0 <= weather.get("relativeHumidityPct", -1) <= 100
                or ("precipitationUncertain" in weather and type(weather["precipitationUncertain"]) is not bool)
                or weather.get("precipitationMm", -1) < 0 or weather.get("windSpeedKmh", -1) < 0 or weather.get("windGustKmh", -1) < 0
                or any(not isinstance(weather.get(key), (int, float)) or not math.isfinite(weather[key]) for key in ("temperatureC", "dewPointC"))
                or set(row.get("targets", {})) != target_keys):
            raise ContractError("HOURLY_VALUES")
    if any({target.get("targetKey") for target in ranking.get("targets", [])} != target_keys for ranking in rankings):
        raise ContractError("RANKING_BINDING")
    for ranking in rankings:
        for target in ranking.get("targets", []):
            for candidate in target.get("bestWindows", []):
                start = dt.datetime.fromisoformat(candidate["fromUtc"].replace("Z", "+00:00"))
                end = dt.datetime.fromisoformat(candidate["toUtcExclusive"].replace("Z", "+00:00"))
                samples = [row for row in hourly if start <= dt.datetime.fromisoformat(row["validAtUtc"].replace("Z", "+00:00")) < end]
                if len(samples) != 2 or any(not weather_gate(row["weather"])[0] for row in samples):
                    raise ContractError("RANKING_WINDOW_WEATHER_GATE")
                sample_targets = [row["targets"][target["targetKey"]] for row in samples]
                if (any(row["solarAltitudeDeg"] > -18 for row in samples)
                        or any(item["altitudeDeg"] < MIN_TARGET_ALTITUDE_DEG for item in sample_targets)):
                    raise ContractError("RANKING_WINDOW_ASTRONOMY_GATE")
                aggregate = next(case["aggregateScore"] for case in suitability.get("cases", [])
                                 if case["setupId"] == ranking["setupId"] and case["targetKey"] == target["targetKey"])
                astro = sum(item["astronomyFactor"] for item in sample_targets) / 2
                weather_value = sum(item["weatherFactor"] for item in sample_targets) / 2
                expected_score = round(100 * (0.6 * astro + 0.3 * weather_value + 0.1 * aggregate / 100), 1)
                if abs(float(candidate.get("advisoryScore", -1)) - expected_score) > 0.051:
                    raise ContractError("RANKING_SCORE")
                expected_penalty = round(100 * (1 - sum(item["lunarSuitabilityFactor"] for item in sample_targets) / 2), 1)
                if abs(float(candidate.get("lunarPenaltyPct", -1)) - expected_penalty) > 0.051:
                    raise ContractError("RANKING_LUNAR_EVIDENCE")
    expected_cases = {(setup_id, target_key) for setup_id in setup_ids for target_key in target_keys}
    cases = suitability.get("cases", [])
    if {(case.get("setupId"), case.get("targetKey")) for case in cases} != expected_cases:
        raise ContractError("SUITABILITY_BINDING")
    for case in cases:
        components = case.get("components", {})
        if set(components) != set(weights) or any(not 0 <= float(value) <= 100 for value in components.values()) or not 0 <= float(case.get("aggregateScore", -1)) <= 100 or not case.get("reasonCodes"):
            raise ContractError("SUITABILITY_COMPONENTS")
        calculated = aggregate_suitability_score(components)
        if abs(calculated - float(case["aggregateScore"])) > 0.051:
            raise ContractError("SUITABILITY_AGGREGATE")
    for row in hourly:
        for target in row["targets"].values():
            if (not isinstance(target.get("altitudeDeg"), (int, float)) or not -90 <= target["altitudeDeg"] <= 90
                    or not isinstance(target.get("moonSeparationDeg"), (int, float)) or not 0 <= target["moonSeparationDeg"] <= 180):
                raise ContractError("TARGET_ASTRONOMY_VALUES")
            expected_lunar = lunar_suitability_factor(row["moonAltitudeDeg"], row["moonIlluminatedFraction"], target["moonSeparationDeg"])
            if abs(float(target.get("lunarSuitabilityFactor", -1)) - expected_lunar) > 0.000051:
                raise ContractError("LUNAR_FACTOR")
            darkness = max(0.0, min(1.0, -row["solarAltitudeDeg"] / 18.0))
            altitude = max(0.0, min(1.0, target["altitudeDeg"] / 60.0))
            expected_astronomy = round(0.55 * altitude + 0.25 * expected_lunar + 0.20 * darkness, 4)
            if abs(float(target.get("astronomyFactor", -1)) - expected_astronomy) > 0.000051:
                raise ContractError("ASTRONOMY_FACTOR")
    if now is not None:
        current_age = (now - run).total_seconds()
        if current_age < 0 or current_age > 18 * 3600:
            raise ContractError("STALE_PROJECTION")


def coverage_report(start: dt.datetime, series: dict) -> dict:
    """Only public UTC times and fixed variable labels. No values or site metadata."""
    required = night_instants(start)
    common = set.intersection(*(set(series[key]) for key in VARIABLES))
    return {
        "fromUtc": utc(start),
        "toUtcExclusive": utc(required[-1] + dt.timedelta(hours=1)),
        "commonHoursInWindow": sum(t in common for t in required),
        "commonSamplesTotal": len(common),
        "missingUtc": {key: [utc(t) for t in required if t not in series[key]] for key in VARIABLES},
    }


def acquire(now: dt.datetime, run: str | None = None) -> dict:
    site = json.loads(SITE_PATH.read_text(encoding="utf-8"))
    if site.get("lifecycle", {}).get("state") != "APPROVED" or site["sitePayload"].get("classification") != "PROTECTED_EXACT_SITE":
        raise ContractError("SITE_AUTHORITY_UNAVAILABLE")
    geo = site["sitePayload"]["geodesy"]
    run = run or discover_run(now)
    # Resolve all seven listings before downloading any raw input.
    files = {variable: discover_file(run, variable) for variable in VARIABLES}
    series, evidence, total = {}, [], 0
    precipitation_errors = {}
    with tempfile.TemporaryDirectory(prefix="dsg-f9-grib-") as temporary:
        root = Path(temporary)
        for variable in VARIABLES:
            path = root / f"{variable}.grib"
            filename = files[variable]
            size, digest = download(f"{BASE}/{run}/{variable}/{filename}", path)
            total += size
            if total > MAX_TOTAL_BYTES:
                raise ContractError("GRIB_TOTAL_BOUND_EXCEEDED")
            values, unit = read_series(path, geo["latitudeDeg"], geo["longitudeDeg"],
                                       precipitation_errors if variable == "TOT_PREC" else None)
            series[variable] = values
            evidence.append({"variable": variable, "sha256": digest, "byteLength": size, "unit": unit})
        try:
            weather = weather_rows(series, precipitation_errors)
            projection = build_projection(now, run, dt.datetime.now(dt.timezone.utc), weather, evidence, site,
                                          json.loads(F8_PATH.read_text(encoding="utf-8")), json.loads(SUITABILITY_PATH.read_text(encoding="utf-8")))
        except ContractError as error:
            if str(error) in ("CURRENT_NIGHT_NOT_COVERED", "INCOMPLETE_VARIABLE_INTERSECTION"):
                start = night_start(now, site["sitePayload"]["timezoneIana"])
                report = coverage_report(start, series)
                report["reason"] = str(error)
                report["run"] = run if re.fullmatch(r"[0-9]{10}", run) else None
                print("F9_COVERAGE " + json.dumps(report), flush=True)
            raise
    validate_projection(projection)
    return projection


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=OUTPUT_PATH)
    parser.add_argument("--validate", type=Path)
    parser.add_argument("--skip-unchanged", action="store_true")
    parser.add_argument("--normalize-existing", type=Path)
    args = parser.parse_args()
    if args.normalize_existing:
        projection = normalize_existing_projection(json.loads(args.normalize_existing.read_text(encoding="utf-8")),
                                                   dt.datetime.now(dt.timezone.utc))
        args.output.write_text(json.dumps(projection, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print("F9 public projection re-derived; original retrieval timestamps preserved")
        return
    if args.validate:
        validate_projection(json.loads(args.validate.read_text(encoding="utf-8")), dt.datetime.now(dt.timezone.utc))
        print("F9 projection verification OK")
        return
    now = dt.datetime.now(dt.timezone.utc)
    run = discover_run(now)
    if args.skip_unchanged and args.output.is_file():
        try:
            existing = json.loads(args.output.read_text(encoding="utf-8"))
        except (ValueError, OSError):
            existing = {}
        if reusable_projection(existing, run, now):
            print(json.dumps({"status": "UNCHANGED", "run": run, "reason": "same valid run and night"}))
            return
    projection = acquire(now, run=run)
    args.output.write_text(json.dumps(projection, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": "UPDATED", "run": projection["forecast"]["runInitialisationUtc"], "output": str(args.output)}))


if __name__ == "__main__":
    main()
