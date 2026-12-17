"""Evaluate charge recovery on the WFC3/UVIS subsecond F814W references in GO-11665."""
from collections import Counter
from contextlib import ExitStack
from hashlib import file_digest
import json
from pathlib import Path
from runpy import run_path
import sys

base = Path(__file__).resolve().parent
support = Path(r"O:\BKL046-ACS17979-visite-riuscite-v1\verifica-carica-17979.py")
prior = run_path(str(support))
reference = prior["prior"] / "protocollo-astrometria-ngc104.json"
pam_base = prior["pam_base"]
np, fits = prior["np"], prior["fits"]
shorts = {"ib4605gfq": 0.48, "ib4605gpq": 0.48}
longs = {"ib4605ghq": 1210, "ib4605gnq": 1195}
roots = {**shorts, **longs}


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def load(input_path, expected_digest):
    if digest(input_path) != expected_digest:
        raise ValueError(f"Input changed: {input_path}")
    return input_path


def stamp(tables, mapping, pams, root):
    short = root in shorts
    result = prior["extract"](tables, mapping, pams, short)
    if result is not None:
        result["values"] *= (40 if short else 150) / roots[root]
    return result


def measure(tables, ids, mag, pams):
    records = []
    common = Counter()
    for i in np.flatnonzero((mag >= 11) & (mag <= 18)):
        maps = {r: prior["position"](table, i, mag, mag[i]) for r, table in tables.items()}
        if all(maps[r] is not None for r in shorts):
            common["twoShortFootprints"] += 1
        for root in longs:
            if maps[root] is None:
                continue
            long = stamp(tables[root], maps[root], pams, root)
            state, owned = prior["component"](long["dq"])
            if state == "NO_FULL_WELL_AT_CORE":
                continue
            row = dict(gaiaDR3=str(ids[i]), g=float(mag[i]), long=root, centerXY=long["centre"])
            if state is not None:
                records.append(dict(row, status=state))
                continue
            if any(maps[r] is None for r in shorts):
                records.append(dict(row, status="NO_COMPARABLE_SHORT_FOOTPRINT"))
                continue
            observations = [stamp(tables[r], maps[r], pams, r) for r in shorts]
            if any(s is None for s in observations):
                records.append(dict(row, status="SHORT_CENTRE_NOT_VERIFIED"))
                continue
            records.append(dict(row, **prior["compare"](long, observations, owned)))
    return records, dict(common)


def main():
    verify = sys.argv[1:] == ["--verify"]
    if sys.argv[1:] and not verify:
        raise ValueError("Unsupported arguments")
    cfg = json.loads(reference.read_bytes())
    cat = base / "gaia-uvis.csv"
    cfg["catalogueSha256"] = "6acb824ae7b09caed8deccadfa1aa98b672605a3a03d1828b2ad961ae3a5ac1d"
    ids, values = prior["ast"]["catalogue"](cat, cfg)
    prior["extract"].__globals__["CONFIG"] = cfg
    pams = {}
    pam_path=base/"pam-pins.json"
    for row in json.loads(pam_path.read_bytes()):
        image=fits.getdata(load(base/row["file"],row["sha256"]),row["hdu"])
        assert image.shape==(2051,4096)
        pams[row["chip"]]=image
    assert set(pams)=={1,2}
    footprint=base/"riscontro-impronte-uvis-ultrabrevi.json"
    files={r["root"]:r for r in json.loads(footprint.read_bytes())["files"]}
    deep_cfg=dict(cfg,anchorGmag=[18.5,21.5])
    short_cfg=dict(cfg,anchorGmag=[11.0,17.5])
    short_controls={}
    previous=base/"riscontro-carica-uvis-f814w.json"
    previous_stats=json.loads(previous.read_bytes())["astrometry"]
    with ExitStack() as stack:
        tables = {}
        for root, exposure in roots.items():
            meta = files[root]
            path = load(base / "flc" / meta["leaf"], meta["sha256"])
            h = stack.enter_context(fits.open(path, memmap=False))
            header = h[0].header
            if (header["ROOTNAME"].lower() != root or header["EXPTIME"] != exposure or
                header["FILTER"]!="F814W" or header["PROPOSID"]!=11665 or
                header["EXPFLAG"] != "NORMAL" or header["CCDGAIN"] != 1.5 or
                header["SUBARRAY"] or header["DETECTOR"] != "UVIS" or
                any(h["SCI", ext].header["BUNIT"].upper() != "ELECTRONS" for ext in (1, 2))):
                raise ValueError(f"Input metadata mismatch: {root}")
            tables[root] = prior["positions"](h, values, deep_cfg if root in longs else short_cfg)
            if root in shorts:
                standard=prior["positions"](h,values,cfg)
                short_controls[root]=dict(shutter=header["SHUTRPOS"],flash=header["FLASHDUR"],
                    standardAstrometry={str(row["chip"]):row["stats"] for row in standard.values()})
        stats = {root: {str(row["chip"]): row["stats"] for row in table.values()}
                 for root, table in tables.items()}
        assert all(stats[root]==previous_stats[root] for root in longs)
        records, common = measure(tables, ids, values[:, 5], pams)
    passed = [r for r in records if r.get("longAgreesWithinFivePct")]
    count = dict(Counter(r["status"] for r in records))
    report = dict(exposureSeconds=roots, inputFootprintsSha256=digest(footprint),
                  astrometricProtocolSha256=digest(reference), effectiveProtocol=cfg, longAnchorGmag=deep_cfg["anchorGmag"],pamReceiptSha256=digest(pam_path),
                  guideGaiaQuerySha256=digest(base / "gaia-uvis.adql"),
                  verifierDependencySha256=digest(support), astrometry=stats,
                  brightAnchorRange=short_cfg["anchorGmag"], standardShortControls=short_controls,
                  priorLongTrialSha256=digest(previous),longFitsExactlyReproduced=True,
                  catalogueRowsWithMotion=len(ids), candidateMagnitudeG=[11, 18], aperturePx=12,
                  commonCoverage=common, minimumCommonSupport=0.97,
                  statuses=count, withinFivePct=len(passed),
                  uniquePassingSources=len({r["gaiaDR3"] for r in passed}),
                  trials=records, scientificClosures=0)
    payload = (json.dumps(report, indent=2, allow_nan=False, sort_keys=True) + "\n").encode()
    path = base / "riscontro-carica-uvis-ultrabrevi.json"
    if verify:
        if payload != path.read_bytes():
            raise ValueError("Replay differs")
    else:
        with path.open("xb") as stream:
            stream.write(payload)
    print(json.dumps(dict(astrometry={r: {c: v["status"] for c, v in chips.items()} for r, chips in stats.items()},
                          common=common, statuses=count, measured=count.get("MEASURED", 0), passes=len(passed))))


if __name__ == "__main__":
    main()
