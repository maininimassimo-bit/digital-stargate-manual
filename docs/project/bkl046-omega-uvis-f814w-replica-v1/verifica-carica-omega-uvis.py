"""Evaluate charge recovery on the WFC3/UVIS F814W frames in GO-15594 and GO-12339."""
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
shorts = {"idva07oqq": 50, "ibla01eiq": 40}
longs = {"idva07osq": 697, "idva07owq": 697}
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
    cfg["catalogueSha256"] = "72eaf3c4153398c90b5d1753d83e2abc27a95237081d2b7f3b8c84264572a463"
    ids, values = prior["ast"]["catalogue"](cat, cfg)
    prior["extract"].__globals__["CONFIG"] = cfg
    pams = {}
    pam_source=Path(r"O:\BKL046-NGC2808-F814W-UVIS-v1")
    pam_path=pam_source/"pam-pins.json"
    for row in json.loads(pam_path.read_bytes()):
        image=fits.getdata(load(pam_source/row["file"],row["sha256"]),row["hdu"])
        assert image.shape==(2051,4096)
        pams[row["chip"]]=image
    assert set(pams)=={1,2}
    footprint=base/"riscontro-impronte-omega12339.json"
    geometry=json.loads(footprint.read_bytes())
    files={r["root"]:r for r in geometry["frames"]}
    pairs=[p["minimum"] for p in geometry["pairs"] if set(p["roots"])<=set(roots)]
    assert len(pairs)==6 and min(pairs)>=.8
    deep_cfg=dict(cfg,anchorGmag=[18.5,21.5])
    with ExitStack() as stack:
        tables = {}
        for root, exposure in roots.items():
            meta = files[root]
            path = load(base / "flc" / meta["leaf"], meta["sha256"])
            h = stack.enter_context(fits.open(path, memmap=False))
            header = h[0].header
            if (header["ROOTNAME"].lower() != root or header["EXPTIME"] != exposure or
                header["FILTER"]!="F814W" or header["PROPOSID"]!=meta["program"] or
                header["EXPFLAG"] != "NORMAL" or header["CCDGAIN"] != 1.5 or
                header["SUBARRAY"] or header["DETECTOR"] != "UVIS" or
                any(h["SCI", ext].header["BUNIT"].upper() != "ELECTRONS" for ext in (1, 2))):
                raise ValueError(f"Input metadata mismatch: {root}")
            tables[root] = prior["positions"](h, values, deep_cfg if root in longs else cfg)
        stats = {root: {str(row["chip"]): row["stats"] for row in table.values()}
                 for root, table in tables.items()}
        records, common = measure(tables, ids, values[:, 5], pams)
    passed = [r for r in records if r.get("longAgreesWithinFivePct")]
    count = dict(Counter(r["status"] for r in records))
    report = dict(exposureSeconds=roots, minimumPairOverlap=min(pairs), dqMode="archived", inputFootprintsSha256=digest(footprint),
                  astrometricProtocolSha256=digest(reference), effectiveProtocol=cfg, longAnchorGmag=deep_cfg["anchorGmag"],pamReceiptSha256=digest(pam_path),
                  guideGaiaQuerySha256=digest(base / "gaia-uvis.adql"),
                  verifierDependencySha256=digest(support), astrometry=stats,
                  catalogueRowsWithMotion=len(ids), candidateMagnitudeG=[11, 18], aperturePx=12,
                  commonCoverage=common, minimumCommonSupport=0.97,
                  statuses=count, withinFivePct=len(passed),
                  uniquePassingSources=len({r["gaiaDR3"] for r in passed}),
                  trials=records, scientificClosures=0)
    payload = (json.dumps(report, indent=2, allow_nan=False, sort_keys=True) + "\n").encode()
    path = base / "riscontro-carica-omega-uvis-f814w.json"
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
