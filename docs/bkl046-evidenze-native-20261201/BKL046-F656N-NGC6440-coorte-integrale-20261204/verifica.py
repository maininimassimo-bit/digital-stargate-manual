from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).parent
ROOT = HERE.parent
BASE = ROOT / "BKL046-F656N-NGC6440-supporto-gaia-coppie-20261204"
VERIFIER_SHA = "5cc11b9bb3b66b1af1da42445ba85638c7dba9f927d62fc3aab56f5a762ab1a8"
HISTORICAL_SHA = "542aece4bad43b9c11e52931b45caed70ad1a8c2315fb0d8d90800adf39e8545"


def checked(path, expected):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != expected:
        raise ValueError(f"Pin differs for {path.name}")
    return raw


def once(source, old, new):
    if source.count(old) != 1:
        raise ValueError(f"Source anchor differs: {old}")
    return source.replace(old, new, 1)


def main():
    report_arg, plan_pin, intake_pin = sys.argv[1:]
    report = Path(report_arg)
    plan = json.loads(checked(HERE / "protocollo.json", plan_pin))
    new = json.loads(checked(HERE / "ingressi.json", intake_pin))
    if (new["protocolSha256"] != plan_pin or new["gaiaSha256"] != plan["gaiaSha256"]
            or [row["root"] for row in new["files"]] != plan["new"]):
        raise ValueError("Frozen cohort differs")
    historic = json.loads(checked(BASE / "riscontro.json", HISTORICAL_SHA))
    script = BASE / "verifica.py"
    source = checked(script, VERIFIER_SHA).decode()
    source = once(source, 'require(manifest["gaiaSha256"]==CAT and len(manifest["files"])==4,"MANIFEST_SCOPE")',
                  'require(manifest["gaiaSha256"]==CAT and len(manifest["files"])==(18 if directory==EXPANSION else 4),"MANIFEST_SCOPE")')
    source = once(source, 'ordered=sorted(visits,key=lambda key:visits[key]["date"])',
                  'ordered=sorted(visits,key=lambda key:(visits[key]["date"],key))')
    source = once(source, 'require(len(ordered)==len({row["date"] for row in visits.values()})==12,"VISIT_SCOPE")',
                  'require(len(ordered)==30 and len({row["date"] for row in visits.values()})==15,"VISIT_SCOPE")')
    source = once(source, 'for a,b in combinations(ordered,2):\n',
                  'for a,b in combinations(ordered,2):\n            if visits[a]["date"]==visits[b]["date"]:\n                continue\n')
    source = once(source, 'require(len(pairs)==66,"PAIR_COUNT")', 'require(len(pairs)==420,"PAIR_COUNT")')
    source = once(source, 'return dict(schema="BKL046_NGC6440_GAIA_MASK_SUPPORT_BOUND_V1"',
                  'return dict(schema="BKL046_NGC6440_GAIA_MASK_SUPPORT_BOUND_FULL_V1"')
    scope = {"__name__": "frozen_support", "__file__": str(script), "EXPANSION": HERE.name}
    exec(compile(source, str(script), "exec"), scope)
    scope["ARCH"][HERE.name] = intake_pin
    original_run_screen = scope["run_screen"]

    def bind(prior):
        screen = original_run_screen(prior)

        def verify(*args):
            result = screen(*args)
            pairs = {tuple(row["exposures"]): row for row in result["pairs"]}
            if list(pairs) != list(map(tuple, plan["differentDatePairs"])):
                raise ValueError("Computed cohort differs from frozen list")
            if any(pairs[tuple(row["exposures"])] != row for row in historic["pairs"]):
                raise ValueError("Historical 66-pair replay differs")
            result["historicalPairsReplayed"] = len(historic["pairs"])
            result["historicalReportSha256"] = HISTORICAL_SHA
            result["fullCohortPlanSha256"] = plan_pin
            result["fullCohortIntakeSha256"] = intake_pin
            result["eligiblePairCount"] = sum(bool(row["potentiallySufficientVerificationClasses"])
                                              for row in result["pairs"])
            result["greatestCleanZeroPointCount"] = max(row["beforeProfileNumericalCuts"]["clean"][0]
                                                        for row in result["pairs"])
            return result
        return verify

    scope["run_screen"] = bind
    sys.argv = [sys.argv[0], str(report)]
    scope["main"]()
    data = report.read_bytes()
    result = json.loads(data)
    print(json.dumps({key: result[key] for key in ("historicalPairsReplayed", "eligiblePairCount",
                                                   "greatestCleanZeroPointCount")}))
    print(sha256(data).hexdigest())


if __name__ == "__main__":
    main()