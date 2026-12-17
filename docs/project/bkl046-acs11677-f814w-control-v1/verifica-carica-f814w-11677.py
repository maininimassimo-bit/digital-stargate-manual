"""Evaluate charge recovery on the common, independently observed F814W field."""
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
footprint = base / "impronte-f814w-11677.json"
geometry = json.loads(footprint.read_bytes())
files = geometry["inventory"]
trials = geometry["rankedThreeVisitTrials"][:3]
assert len(trials) == 3 and all(t["minimumCoverage"] >= geometry["threshold"] for t in trials)
shorts = {r for t in trials for r in t["roots"][:2]}
longs = {t["roots"][2]: tuple(t["roots"][:2]) for t in trials}
assert len(longs) == 3
roots = {r: files[r]["seconds"] for r in sorted(shorts | longs.keys())}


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
        for root, refs in longs.items():
            if maps[root] is None:
                continue
            long = stamp(tables[root], maps[root], pams, root)
            state, owned = prior["component"](long["dq"])
            if state == "NO_FULL_WELL_AT_CORE":
                continue
            row = dict(gaiaDR3=str(ids[i]), g=float(mag[i]), long=root, shorts=refs, centerXY=long["centre"])
            if state is not None:
                records.append(dict(row, status=state))
                continue
            if any(maps[r] is None for r in refs):
                records.append(dict(row, status="NO_COMPARABLE_SHORT_FOOTPRINT"))
                continue
            observations = [stamp(tables[r], maps[r], pams, r) for r in refs]
            if any(s is None for s in observations):
                records.append(dict(row, status="SHORT_CENTRE_NOT_VERIFIED"))
                continue
            records.append(dict(row, **prior["compare"](long, observations, owned)))
    return records, dict(common)


def main():
    args = sys.argv[1:]
    verify = "--verify" in args
    faint = "--faint-deep" in args
    if len(args) != len(set(args)) or not set(args) <= {"--verify", "--faint-deep"}:
        raise ValueError("Unsupported arguments")
    cfg = json.loads(reference.read_bytes())
    deep_cfg = dict(cfg, anchorGmag=[18.5, 21.5]) if faint else None
    cat = base / "gaia-47tuc.csv"
    cfg["catalogueSha256"] = "377a40a1b63213cc0fd260c2f6375ae5d0fac0235d7133f0635c461a112634cb"
    ids, values = prior["ast"]["catalogue"](cat, cfg)
    prior["extract"].__globals__["CONFIG"] = cfg
    pams = {}
    pam_hashes = json.loads((pam_base / "protocollo.json").read_bytes())["files"]
    for chip in (1, 2):
        path = pam_base / f"wfc{chip}_newpam.fits"
        pams[chip] = fits.getdata(load(path, pam_hashes[path.name]))
    with ExitStack() as stack:
        tables = {}
        for root, exposure in roots.items():
            meta = files[root]
            path = load(base / "flc" / meta["file"], meta["sha256"])
            h = stack.enter_context(fits.open(path, memmap=False))
            header = h[0].header
            if (header["ROOTNAME"].lower() != root or header["EXPTIME"] != exposure or
                "F814W" not in (header["FILTER1"], header["FILTER2"]) or
                header["EXPFLAG"] != "NORMAL" or header["CCDGAIN"] != 2 or
                header["SUBARRAY"] or header["DETECTOR"] != "WFC" or
                any(h["SCI", ext].header["BUNIT"].upper() != "ELECTRONS" for ext in (1, 2))):
                raise ValueError(f"Input metadata mismatch: {root}")
            tables[root] = prior["positions"](h, values, deep_cfg if faint and root in longs else cfg)
        stats = {root: {str(row["chip"]): row["stats"] for row in table.values()}
                 for root, table in tables.items()}
        records, common = measure(tables, ids, values[:, 5], pams)
    passed = [r for r in records if r.get("longAgreesWithinFivePct")]
    count = dict(Counter(r["status"] for r in records))
    report = dict(exposureSeconds=roots, inputFootprintsSha256=digest(footprint),
                  astrometricProtocolSha256=digest(reference), effectiveProtocol=cfg,
                  guideGaiaQuerySha256=digest(base / "gaia-47tuc.adql"),
                  verifierDependencySha256=digest(support), astrometry=stats,
                  catalogueRowsWithMotion=len(ids), candidateMagnitudeG=[11, 18], aperturePx=12,
                  commonCoverage=common, minimumCommonSupport=0.97,
                  statuses=count, threeVisitCandidates=trials, withinFivePct=len(passed),
                  uniquePassingSources=len({r["gaiaDR3"] for r in passed}),
                  trials=records, scientificClosures=0)
    if faint:
        report["longAnchorGmagDiagnostic"] = deep_cfg["anchorGmag"]
        report["priorTrialSha256"] = digest(base / "riscontro-carica-f814w-11677.json")
    payload = (json.dumps(report, indent=2, allow_nan=False, sort_keys=True) + "\n").encode()
    name = "riscontro-carica-f814w-11677-faint.json" if faint else "riscontro-carica-f814w-11677.json"
    path = base / name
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
