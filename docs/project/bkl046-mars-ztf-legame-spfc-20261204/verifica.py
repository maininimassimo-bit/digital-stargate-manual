import hashlib
import json
import math
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(sys.argv[1])
INSTALL = Path(sys.argv[2])
NS = "{http://www.pixinsight.com/xspd}"
PLAN = "BKL046-MARS-ZTF-piano-scientifico-20261203/piano.json"
GAIA = "BKL046-MARS-ZTF-inventario-Gaia-SP-20261204/riscontro.json"
XP = "BKL046-MARS-ZTF-XSPD-griglia-XP-20261204/riscontro.json"
MEMBER = "curva/BKL046-ZTF-r-v1.xspd"
FILTER = "BKL046 ZTF r SVO Relative v1"
QE = "Ideal QE curve"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def read_pin(root, name, pin):
    data = (root / name).read_bytes()
    if sha(data) != pin.lower():
        raise ValueError(f"Pin differs for {name}")
    return data


def spectra(data):
    root = ET.fromstring(data)
    if root.tag != NS + "xspd" or root.get("version") != "1.0":
        raise ValueError("Invalid XSPD")
    return root.findall(NS + "Filter")


def exact_entry(entries, name, channel):
    matches = [entry for entry in entries if entry.get("name") == name]
    if len(matches) != 1 or matches[0].get("channel") != channel:
        raise ValueError("Missing or ambiguous XSPD entry")
    return matches[0]


def points(entry):
    values = [float(item) for item in entry.attrib["data"].split(",")]
    pairs = list(zip(values[::2], values[1::2]))
    if (len(values) % 2 or len(pairs) < 2 or not all(math.isfinite(v) for v in values)
            or any(b[0] <= a[0] for a, b in zip(pairs, pairs[1:]))
            or any(w <= 0 or t < 0 for w, t in pairs)):
        raise ValueError("Invalid XSPD points")
    return pairs


def check_qe(entry, response):
    data = points(entry)
    if (data[0][0] > response[0][0] or data[-1][0] < response[-1][0]
            or any(transmission != 1.0 for _, transmission in data)):
        raise ValueError("QE must be unity and cover the entire response")
    return data


def prove():
    plan_pin = "546e083275b4eb6e3087f76826c18f41f1f29121e0942f95a8dd8c0eb71bb8ef"
    gaia_pin = "8808c6c15868f9f0e43a0dacc81cab521b741153b1821915f6b867bd80e15e8d"
    xp_pin = "2b08f6b6017c6650a009aa0df122080f9976f26a71c53f6b3cb44e8a830bc965"
    plan = json.loads(read_pin(ROOT, PLAN, plan_pin))
    catalog = json.loads(read_pin(ROOT, GAIA, gaia_pin))
    xp = json.loads(read_pin(ROOT, XP, xp_pin))
    curves = []
    for key in ("curve", "curveReplica"):
        entry = plan["inputs"][key]
        path = ROOT / entry["path"]
        with path.open("rb") as stream:
            if hashlib.file_digest(stream, "sha256").hexdigest() != entry["sha256"]:
                raise ValueError("Archive pin differs")
            stream.seek(0)
            with ZipFile(stream) as archive:
                if archive.namelist().count(MEMBER) != 1:
                    raise ValueError("Missing or ambiguous response member")
                curves.append(archive.read(MEMBER))
    if curves[0] != curves[1]:
        raise ValueError("Response replicas differ")
    response_entry = exact_entry(spectra(curves[0]), FILTER, "R")
    if response_entry.get("reference") != "SVO Palomar/ZTF.r (filter and CCD)":
        raise ValueError("Unexpected response source")
    response = points(response_entry)
    shipped = "f74d3f6dbfe4e23a6a0dc6211a91b2e0e2de1733b3a6f4bde764fe571795d372"
    installed = spectra(read_pin(INSTALL, "library/filters.xspd", shipped))
    qe_entry = exact_entry(installed, QE, "Q")
    curve = check_qe(qe_entry, response)
    if any(entry.get("name") == FILTER for entry in installed):
        raise ValueError("Unexpected shipped collision with custom curve")
    engine = "src/scripts/AstrometricRegistration/AstrometricRegistrationEngine.js"
    engine_pin = catalog["installedAvailabilityWrapperSha256"]
    source = read_pin(INSTALL, engine, engine_pin).decode("utf-8-sig")
    required = ('P.command = "get-spectra"', 'P.deviceQECurveName = cfg[0].qe || db.defaults.qe',
                'P.grayFilterName = cfg[0].filter || defaultFilter( channels[0] )',
                'G.command = "get-info"', 'G.dataRelease = 4')
    if not all(token in source for token in required):
        raise ValueError("Installed wrapper does not match expected interface")
    controls = {
        "nonUnity": lambda: check_qe(ET.Element("Filter", data="1,1,650,0.98,2500,1"), response),
        "insufficientCoverage": lambda: check_qe(ET.Element("Filter", data="600,1,700,1"), response),
        "duplicateName": lambda: exact_entry([qe_entry, qe_entry], QE, "Q"),
        "wrongChannel": lambda: exact_entry([response_entry], FILTER, "Q"),
    }
    for case, run in controls.items():
        try:
            run()
        except ValueError:
            continue
        raise RuntimeError(f"Control should have failed: {case}")
    return {
        "schema": "BKL046_MARS_ZTF_SPFC_DEPENDENCY_BINDING_DRAFT_V1",
        "sourcePins": {"scientificPlan": plan_pin, "gaiaInventory": gaia_pin, "xpSensitivity": xp_pin,
                       "installedFiltersXspd": shipped, "installedWrapper": engine_pin},
        "filter": {"name": FILTER, "memberSha256": sha(curves[0]), "databaseChannel": "R",
                   "monochromeProcessParameter": "grayFilterName", "knots": len(response),
                   "rangeNm": [response[0][0], response[-1][0]], "includesDetector": True},
        "qe": {"name": QE, "processParameter": "deviceQECurveName", "knots": curve,
               "isUnityOnEntireResponseSupport": True},
        "gaia": {"dataRelease": 4, "archiveBytes": catalog["totalBytes"],
                 "expectedCatalogMembers": catalog["verifiedSmallSet"]},
        "energyInsteadOfPhotonMaxPp": {
            name: value["alternatives"]["energyInsteadOfPhoton"]["maxAbsoluteRelativeAfterScalarPp"]
            for name, value in xp["fields"].items()
        },
        "negativeControlsPassed": list(controls),
        "nativeRequired": [
            "Bind the exact reviewed runtime and a valid Gaia get-info DR3/SP result to the four pinned files.",
            "Capture effective response and QE samples, exact names and actual gray input channel before calibration.",
            "Record the native weighting convention or establish it independently with a discriminating reference.",
            "Retain exact native diagnostics and the immutable post-SPFC frame before any MGC processing.",
        ],
        "nativeVerified": False, "admissionRequested": False, "pixInsightStartedByCheck": False,
        "scientificClosures": 0,
    }


print(json.dumps(prove(), ensure_ascii=True, indent=2, sort_keys=True))