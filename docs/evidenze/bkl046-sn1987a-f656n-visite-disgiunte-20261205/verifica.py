import argparse
from collections import defaultdict
from hashlib import sha256
from itertools import combinations
from pathlib import Path
import sys

parser = argparse.ArgumentParser()
parser.add_argument("chip", type=int, choices=(1, 2))
for name in ("root", "astropy", "scipy", "output"):
    parser.add_argument(name, type=Path)
args = parser.parse_args()
uvis1_dir = args.root / "BKL046-F656N-SN1987A-UVIS1-astrometria-Gaia-20261205"
shared = args.root / "BKL046-F656N-SN1987A-UVIS2-fotometria-censimento-20261205/verifica-fotometria.py"
source_pin = "7ff132fb56af75a91b2faee7e463e533d1b0a3bcd05fec1ae6b5471ff34277c8"
adapter_pin = "e09eb0f718aa767dda02cd560740fbea2e701344817fb816c9effdfcf24f4ff7"
astrometry_pin = "bd45e24aad5684995ea980ed657f432b61ec6179a92d5798bdf8a062cb99e921"
assert sha256(shared.read_bytes()).hexdigest() == source_pin
assert sha256((uvis1_dir / "partizioni-a.json").read_bytes()).hexdigest() == astrometry_pin

def pool(photos, dates, visits, plan, split, sqrt):
    threshold = plan["minimumGroupSize"]
    snr = plan["minimumSnr"]
    assert threshold == snr == 20
    candidates = []
    for left,right in combinations(photos,2):
        if dates[left] == dates[right] or visits[left] == visits[right]:
            continue
        a,b = photos[left],photos[right]
        groups = [set(),set(),set()]
        for star in a.keys() & b.keys():
            if not all("stamp" in record[star][3] for record in (a,b)):
                continue
            group = split(b[star][3]["xy"])
            if group == 1 and not all(record[star][3]["rate"]/sqrt(record[star][3]["variance"]) >= snr
                                      for record in (a,b)):
                continue
            groups[group].add(star)
        candidates.append(((left,right),groups))
    populations = []
    for (first,a),(second,b) in combinations(candidates,2):
        exposure_ids = first+second
        if len({visits[i] for i in exposure_ids}) != 4:
            continue
        merged = [left | right for left,right in zip(a,b,strict=True)]
        ambiguous = (merged[0] & merged[1]) | (merged[0] & merged[2]) | (merged[1] & merged[2])
        counts = [len(g-ambiguous) for g in merged]
        populations.append({"pairs": [first,second], "distinctUtcDates": len({dates[i] for i in exposure_ids}),
                            "distinctVisits": sorted({visits[i] for i in exposure_ids}),
                            "disjointCounts": counts, "ambiguousRoleStarsRemoved": len(ambiguous)})
    assert populations
    best = max(populations,key=lambda r: (min(r["disjointCounts"]),r["disjointCounts"][1],
                                         sum(r["disjointCounts"]),r["pairs"]))
    return {"schema": "BKL046_SN1987A_F656N_DISJOINT_VISIT_SUPPORT_V1", "chip": args.chip,
            "sourcePhotometryCodeSha256": source_pin, "minimumGroupSupport": threshold,
            "visitByExposureFromFitsLinenum": visits, "dateByExposureFromFitsHeader": dates,
            "singlePairsDifferentUtcDatesAndVisits": len(candidates),
            "pairsOfPairsWithDisjointVisits": len(populations),
            "pairsOfPairsWithDisjointUtcDates": sum(r["distinctUtcDates"] == 4 for r in populations),
            "bestBalancedCohort": best, "maximumProfileTrainingSourcesAcrossCohorts": max(r["disjointCounts"][1] for r in populations),
            "cohortsMeetingAllSizeThresholds": sum(min(r["disjointCounts"]) >= threshold for r in populations),
            "allCohorts": populations, "scientificClosures": 0, "noiseCoverageMeasured": False}

def once(text, before, after):
    assert text.count(before) == 1, before
    return text.replace(before,after,1)

def adapt_photometry(text):
    text = once(text, '    dates,photos = {},{}', '    dates,photos,visits = {},{},{}')
    text = once(text, '        dates[key] = head["DATE-OBS"]',
                '        dates[key] = head["DATE-OBS"]\n'
                '        visit, separator, exposure = str(head["LINENUM"]).partition(".")\n'
                '        assert separator and visit and exposure\n'
                '        visits[key] = visit')
    first = text.index("    results = []")
    last = text.index('\n\nif __name__', first)
    snippet = """
    report = pool(photos, dates, visits, plan, p["split"], np.sqrt)
    with Path(output).open("x", encoding="utf-8", newline="\\n") as out:
        print(json.dumps(report,indent=2,sort_keys=True,allow_nan=False),file=out)
"""
    return text[:first]+snippet+text[last:]

if args.chip == 1:
    source = uvis1_dir / "verifica-supporto.py"
    raw = source.read_bytes()
    assert sha256(raw).hexdigest() == adapter_pin
    text = once(raw.decode(),'exec(compile(text, str(source), "exec"), {',
                'exec(compile(adapt_photometry(text), str(source), "exec"), {"pool": pool,')
    sys.argv = [str(source), str(args.root), str(args.astropy), str(args.scipy),
                str(uvis1_dir / "partizioni-a.json"), str(args.output)]
    exec(compile(text,str(source),"exec"),{"pool":pool,"adapt_photometry":adapt_photometry})
else:
    text = adapt_photometry(shared.read_text(encoding="utf-8"))
    sys.argv = [str(shared), str(args.astropy), str(args.scipy), str(args.output)]
    exec(compile(text,str(shared),"exec"),{"__file__":str(shared),"__name__":"__main__","pool":pool})