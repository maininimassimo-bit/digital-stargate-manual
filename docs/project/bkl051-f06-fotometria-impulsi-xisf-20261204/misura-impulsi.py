"""Bind optical-pulse photometry to full-read XISF originals before edge reconstruction."""
from decimal import Decimal
from fractions import Fraction
from hashlib import sha256
import json
from pathlib import Path
import re

PINS = {
    "BKL051-F06-lettura-pixel-controllata-20261204/misura.py":
        "71ba4180b6d936e15fc166b017b9307fbf16fb22a52c5b75029e5d6d464dd935",
    "archive-suitability-20261023-r1/header_reader.py":
        "7c56fc19fe8838ebeab284171cbb9d95c2e95fb78a9bfe3b106f55e79c040869",
    "BKL051-F06-riferimento-ottico-impulsi-20261204/stima-estremi.py":
        "c6871dcf2f3a535153a619f918a3c976f95efa28262b4e878058f2bd6cfaae9b",
}
LEAF = re.compile(r"[A-Za-z0-9_-]+\.xisf")
SHA = re.compile(r"[a-f0-9]{64}")
KINDS = {"pulse": "FLAT", "pulseDark": "DARK", "short": "FLAT", "shortDark": "DARK",
         "long": "FLAT", "longDark": "DARK"}
SETTINGS = {"INSTRUME": "695A-M", "XBINNING": "1", "YBINNING": "1", "GAIN": "15",
            "OFFSET": "132", "SET-TEMP": "-10.0"}

def need(valid, code):
    if not valid:
        raise ValueError(code)

def sha(raw):
    return sha256(raw).hexdigest()

def packet(value):
    return json.dumps(value, separators=(",", ":"), sort_keys=True, allow_nan=False).encode()

def load(base, relative):
    file = base / relative
    raw = file.read_bytes()
    need(sha(raw) == PINS[relative], "F06_PATCH_CODE_PIN")
    scope = {"__name__": "f06_patch_pinned_dependency", "__file__": str(file)}
    exec(compile(raw, str(file), "exec"), scope)
    return scope

def count(value):
    need(type(value) is int and value >= 0, "F06_PATCH_POLICY_INTEGER")
    return value

def ceil(value):
    return -(-value.numerator // value.denominator)

def floor(value):
    return value.numerator // value.denominator

def signal(frame, dark, region, cap, error, np):
    x, y, w, h = region
    a = frame[y:y+h, x:x+w].astype(np.int64)
    b = dark[y:y+h, x:x+w].astype(np.int64)
    need(bool(np.all((a > 0) & (b > 0) & (a < cap) & (b < cap))), "F06_PATCH_RAIL")
    delta = int((a-b).sum())
    bound = error*w*h
    need(delta + bound >= 0, "F06_PATCH_NEGATIVE_SIGNAL")
    return max(0, delta - bound), delta + bound

def rate_bound(signal_band, duration, guard_ppm):
    low, high = map(lambda value: Fraction(value, duration), signal_band)
    return low*(1-Fraction(guard_ppm, 1_000_000)), high*(1+Fraction(guard_ppm, 1_000_000))

def validate(base, root, policy_raw, witness_raw, manifest_raw, np):
    raw_py, head_py, solve_py = (load(base, leaf) for leaf in PINS)
    policy, witness, manifest = (json.loads(v, object_pairs_hook=solve_py["object_pairs"])
                                 for v in (policy_raw, witness_raw, manifest_raw))
    need(manifest["schema"] == "BKL051_F06_OPTICAL_XISF_INGRESS_V1" and
         manifest["witnessSha256"] == sha(witness_raw) and manifest["policySha256"] == sha(policy_raw),
         "F06_PATCH_WITNESS_PINS")
    need(set(manifest["frames"]) == set(KINDS) and all(SHA.fullmatch(manifest[field])
         for field in ("photodiodeLogSha256", "patchCalibrationSha256")), "F06_PATCH_FRAME_LIST")
    need(manifest["patchCalibrationSha256"] == policy["patchCalibrationSha256"], "F06_PATCH_CALIBRATION_PIN")
    hz = count(policy["frequencyHz"])
    cap = count(manifest["linearityCapAdu"])
    error = count(manifest["differenceBudgetAduPerPixel"])
    guard = count(manifest["rateGuardPpm"])
    need(all(manifest[k] == policy["pixelLimits"][k] for k in ("linearityCapAdu",
         "differenceBudgetAduPerPixel", "rateGuardPpm")), "F06_PATCH_LIMIT_POLICY")
    need(hz > 0 and 0 < cap <= 65535 and guard < 1_000_000, "F06_PATCH_POLICY_BOUNDS")
    root = root.resolve(strict=True)
    imgs, headers, pixels_seen, files_seen = {}, {}, set(), set()
    for role, kind in KINDS.items():
        row = manifest["frames"][role]
        need(LEAF.fullmatch(row["relative"]) and SHA.fullmatch(row["headerSha256"]) and SHA.fullmatch(row["fileSha256"])
             and row["fileSha256"] not in files_seen, "F06_PATCH_FRAME_PIN")
        leaf = root / row["relative"]
        before = leaf.lstat()
        fields = head_py["header"]({"path": str(leaf), "bytes": before.st_size,
                                    "mtimeNS": before.st_mtime_ns, "fileID": before.st_ino})
        need(fields["headerSha256"] == row["headerSha256"] and not fields["duplicateSelectedKeywords"],
             "F06_PATCH_HEADER_BINDING")
        kw = fields["keywords"]
        need(all(kw.get(k) == [v] for k, v in SETTINGS.items()) and kw["IMAGETYP"] == [kind] and kw.get("FILTER") == [policy["filterName"]]
             and len(kw["EXPTIME"]) == 1, "F06_PATCH_CAMERA_SETTINGS")
        header_exptime = Decimal(kw["EXPTIME"][0])
        need(header_exptime.is_finite() and header_exptime > 0, "F06_PATCH_HEADER_EXPOSURE")
        headers[role] = header_exptime
        pixels, pin = raw_py["raw_pixels"](root, row, kind, raw_py["metadata"](before), np)
        need(pin not in pixels_seen, "F06_PATCH_DUPLICATE_PIXELS")
        imgs[role] = pixels
        pixels_seen.add(pin)
        files_seen.add(row["fileSha256"])
    for role in ("pulse", "short", "long"):
        need(headers[role] == headers[role+"Dark"], "F06_PATCH_DARK_DURATION")
    short, long = (count(manifest["referenceOpticalTicks"][k]) for k in ("short", "long"))
    need(0 < short < long and Decimal(short) <= headers["short"] * hz and
         Decimal(long) <= headers["long"] * hz, "F06_PATCH_REFERENCE_DURATION")
    need(witness["counterId"] == policy["counterId"] and witness["frequencyHz"] == hz and
         witness["photodiodeLogSha256"] == manifest["photodiodeLogSha256"], "F06_PATCH_PHOTODIODE_SCOPE")
    groups, rows = [], []
    for p in witness["pulses"]:
        region = list(map(count, p["region"]))
        x, y, w, h = region
        need(w > 0 and h > 0 and x+w <= raw_py["WIDTH"] and y+h <= raw_py["HEIGHT"], "F06_PATCH_GEOMETRY")
        need(all(y+h <= j or j+n <= y or x+w <= i or i+m <= x for i,j,m,n in groups), "F06_PATCH_REGION_OVERLAP")
        groups.append(region)
        three = {role: signal(imgs[role], imgs[role+"Dark"], region, cap, error, np)
                 for role in ("pulse", "short", "long")}
        lo, hi = rate_bound(three["short"], short, guard), rate_bound(three["long"], long, guard)
        real_rate = max(lo[0], hi[0]), min(lo[1], hi[1])
        need(real_rate[0] > 0 and real_rate[0] <= real_rate[1], "F06_PATCH_NONLINEAR_REFERENCE")
        rounded = [floor(real_rate[0]), ceil(real_rate[1])]
        need(rounded[0] > 0, "F06_PATCH_RATE_RESOLUTION")
        rows.append({"id": p["id"], "patchId": p["patchId"], "startTick": p["startTick"], "endTick": p["endTick"],
                     "backgroundSubtractedSignal": three["pulse"], "signalPerTick": rounded,
                     "photometryStatus": "linear_unsaturated_calibrated",
                     "responseModel": "bounded_constant_rate_independent_patch"})
    photometry = {"schema": "BKL051_F06_OPTICAL_PATCH_FLUX_MEASUREMENT_V1",
                  "frames": manifest["frames"], "manifestSha256": sha(manifest_raw), "pulses": rows,
                  "photodiodeAndCalibrationAuthenticatedHere": False}
    observations = {"schema": "BKL051_F06_OPTICAL_PULSE_FRAME_V1", "policySha256": sha(policy_raw),
                    "counterId": policy["counterId"], "frequencyHz": hz,
                    "patchCalibrationSha256": manifest["patchCalibrationSha256"],
                    "cameraFrameSha256": manifest["frames"]["pulse"]["fileSha256"],
                    "photodiodeLogSha256": manifest["photodiodeLogSha256"],
                    "patchFluxRecordSha256": sha(packet(photometry)),
                    "coarseStartBracketTick": witness["coarseStartBracketTick"],
                    "coarseEndBracketTick": witness["coarseEndBracketTick"], "pulses": rows}
    return {"schema": "BKL051_F06_OPTICAL_ORIGINALS_EDGE_LAB_V1", "photometry": photometry,
            "edge": solve_py["solve"](policy_raw, packet(observations)),
            "fullReadXisfFrames": len(files_seen), "scientificClosures": 0, "nativeAdmissionRequested": False}
