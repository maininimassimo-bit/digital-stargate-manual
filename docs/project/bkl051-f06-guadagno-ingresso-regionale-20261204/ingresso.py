"""Measure monitor-conditioned pair gains using verified original XISF files."""
import argparse
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import sys

BASE = Path(__file__).resolve().parent.parent
PINS = {
    "regions": ("BKL051-F06-guadagno-regioni-rapporto-comune-20261204/regioni.py",
                "5632c06304f4ce94f146864a812c58123c116b81bc2ac7634f1d54f123cd052e"),
    "pixels": ("BKL051-F06-lettura-pixel-controllata-20261204/misura.py",
               "71ba4180b6d936e15fc166b017b9307fbf16fb22a52c5b75029e5d6d464dd935"),
    "monitor": ("BKL051-F06-illuminazione-inviluppo-20261204/inviluppo.py",
                "b96aeae7a28ffeb3d36b1a1adacd23ea094d8f419b15de9a47d22b5c5325a8b4"),
    "gain": ("BKL051-F06-guadagno-incertezza-monitor-20261204/guadagno.py",
             "da89440543b744482d9b3bf46e9c7c7beddfee01867652da9048c6acdeb8d4c9"),
}


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def digest(data):
    return sha256(data).hexdigest()


def modules():
    found = {}
    for key, (name, pin) in PINS.items():
        leaf = BASE/name
        raw = leaf.read_bytes()
        require(digest(raw) == pin, "F06_JOIN_MODULE_PIN")
        scope = {"__file__": str(leaf)}
        exec(compile(raw, str(leaf), "exec"), scope)
        found[key] = scope
    return found


def run(root, sessions, plan, logs, np, mod):
    root = root.resolve(strict=True)
    pixels, monitor, gain = (mod[key] for key in ("pixels", "monitor", "gain"))
    previous = pixels["modules"]()
    reader_impl = previous[pixels["HEADER"]]["header"]
    validate = previous[pixels["INTAKE"]]["validate"]
    identity, checked = {}, {}

    def reader(record):
        leaf = Path(record["path"])
        before = pixels["metadata"](leaf.lstat())
        head = reader_impl(record)
        require(pixels["metadata"](leaf.lstat()) == before, "F06_JOIN_HEADER_OBJECT_CHANGED")
        identity[leaf] = before
        pin = head["headerSha256"]
        require(pin not in checked, "F06_JOIN_HEADER_REUSED")
        fields = head["keywords"]
        raw_stamp, = fields["DATE-OBS"]
        require(monitor["HEADER_UTC"].fullmatch(raw_stamp), "F06_JOIN_UTC")
        utc = datetime.fromisoformat(raw_stamp.replace("Z", "+00:00")).astimezone(timezone.utc)
        checked[pin] = utc.isoformat().replace("+00:00", "Z"), fields["EXPTIME"][0]
        return head

    header_result = monitor["preflight"](root, sessions, plan, reader, validate, logs)
    max_gap = monitor["microseconds"](plan["maxMatchedFlatDarkSeconds"], 3600, allow_zero=True)
    max_span = monitor["number"](plan["maxPairGainRelativeSpan"])
    require(0 < max_span < 2, "F06_JOIN_GAIN_LIMIT")
    regional_limit = monitor["number"](plan["maxRegionalGainGap"])
    require(0 < regional_limit < 2, "F06_JOIN_REGIONAL_LIMIT")
    seen, pinned_files, results = set(), [], []
    spatial_counts = dict(WITHIN_FOR_ALL_RATIOS=0, OUTSIDE_FOR_ALL_RATIOS=0,
                          INCONCLUSIVE_OVER_RATIO_RANGE=0)

    def frame(row, kind):
        values, payload = pixels["raw_pixels"](root, row, kind, identity[root/row["relative"]], np)
        require(payload not in seen, "F06_JOIN_REUSED_PIXELS")
        seen.add(payload)
        pinned_files.append(dict(headerSha256=row["headerSha256"], fileSha256=row["fileSha256"],
                                 pixelSha256=payload))
        return values

    for session in sessions:
        monitor_pin = session["illuminationLogSha256"]
        model, error = monitor["load"](logs[monitor_pin], monitor_pin, plan)
        pairs = []
        for level in session["levels"]:
            flat, dark = level["flatPairs"], level["darkPairs"]
            pairing = level["matchedDarkPairByFlat"]
            require(type(pairing) is list and all(type(i) is int for i in pairing)
                    and len(pairing) == len(flat) and sorted(pairing) == list(range(len(dark))),
                    "F06_JOIN_DARK_BIJECTION")
            for flat_rows, dark_idx in zip(flat, pairing, strict=True):
                dark_rows = dark[dark_idx]
                bounds, gaps = [], []
                for f, d in zip(flat_rows, dark_rows, strict=True):
                    f_at, f_time = checked[f["headerSha256"]]
                    d_at, _ = checked[d["headerSha256"]]
                    gap = abs(monitor["at"](f_at)-monitor["at"](d_at))
                    require(gap <= max_gap, "F06_JOIN_DARK_ARM_TOO_FAR")
                    gaps.append(gap)
                    duration = monitor["microseconds"](f_time, 86400)
                    bounds.extend(model.means(monitor["at"](f_at), duration, error)[:2])
                flats = tuple(frame(f, "FLAT") for f in flat_rows)
                darks = tuple(frame(d, "DARK") for d in dark_rows)
                row = gain["pair"](flats, darks, *bounds, max_span, np)
                spatial = mod["regions"]["compare"](flats, darks, row["ratioLower"], row["ratioUpper"],
                                                     regional_limit, np)
                for region in spatial["regions"]:
                    spatial_counts[region["decision"]] += 1
                # Serialize rational bounds without rounding them inward.
                pairs.append(dict(seconds=level["seconds"], armGapsMicros=gaps,
                    flatHeaderSha256=[r["headerSha256"] for r in flat_rows],
                    darkHeaderSha256=[r["headerSha256"] for r in dark_rows],
                    monitorMeans=[str(value) for value in bounds],
                    gain={key: str(value) for key, value in row.items()}, spatialGain=spatial))
        results.append(dict(illuminationLogSha256=monitor_pin, pairs=pairs))
    require(len(pinned_files) == len(checked), "F06_JOIN_INCOMPLETE_PIXEL_ROSTER")
    return dict(schema="BKL051_F06_PINNED_MONITOR_GAIN_INTAKE_V2", headerAndMonitor=header_result,
                files=pinned_files, sessions=results, spatialCounts=spatial_counts,
                allSpatialChecksWithinPlan=(sum(spatial_counts.values()) >
                                            0 and not spatial_counts["OUTSIDE_FOR_ALL_RATIOS"]
                                            and not spatial_counts["INCONCLUSIVE_OVER_RATIO_RANGE"]),
                scientificQualified=False,
                nativeAdmissionRequested=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("root", "plan", "sessions", "monitor-dir", "numpy-dir", "out"):
        parser.add_argument("--"+name, type=Path, required=True)
    for name in ("plan-sha256", "sessions-sha256"):
        parser.add_argument("--"+name, required=True)
    args = parser.parse_args()
    mod = modules()
    def read(path, pin):
        raw = path.read_bytes()
        require(digest(raw) == pin, "F06_JOIN_INPUT_PIN")
        return json.loads(raw, object_pairs_hook=mod["monitor"]["unique"])

    plan = read(args.plan, args.plan_sha256)
    sessions = read(args.sessions, args.sessions_sha256)
    logs = {}
    for session in sessions:
        pin = session["illuminationLogSha256"]
        require(type(pin) is str and mod["monitor"]["DIGEST"].fullmatch(pin),
                "F06_JOIN_MONITOR_DIGEST")
        log = args.monitor_dir/f"{pin}.json"
        require(log.is_file(), "F06_JOIN_MONITOR_MISSING")
        logs[pin] = log.read_bytes()
    sys.path.insert(0, str(args.numpy_dir))
    import numpy as np
    result = run(args.root, sessions, plan, logs, np, mod)
    result.update(planSha256=args.plan_sha256, sessionsSha256=args.sessions_sha256)
    with args.out.open("x", encoding="utf-8", newline="\n") as out:
        print(json.dumps(result, indent=2, sort_keys=True, allow_nan=False), file=out)


if __name__ == "__main__":
    main()
