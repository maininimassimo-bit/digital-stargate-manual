from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).parent
ROOT = HERE.parent
CORE = ROOT / "BKL046-F656N-NGC6440-coorte-integrale-20261204"
BASE = ROOT / "BKL046-F656N-NGC6440-supporto-gaia-coppie-20261204"
VERIFIER = "5cc11b9bb3b66b1af1da42445ba85638c7dba9f927d62fc3aab56f5a762ab1a8"


def once(source, old, new):
    if source.count(old) != 1:
        raise ValueError(f"Source anchor differs: {old}")
    return source.replace(old, new, 1)


def main():
    report_arg, plan_pin, intake_pin = sys.argv[1:]
    report = Path(report_arg)
    tools = runpy.run_path(str(HERE / "acquisisci.py"))
    checked = tools["checked"]
    plan = json.loads(checked(HERE / "protocollo.json", plan_pin))
    added = json.loads(checked(HERE / "ingressi.json", intake_pin))
    if added["protocolSha256"] != plan_pin or added["gaiaSha256"] != plan["gaiaSha256"]:
        raise ValueError("Frozen cohort differs")
    core = json.loads(checked(CORE / "riscontro.json", tools["PRIOR_REPORT"]))
    raw = (json.dumps({"gaiaSha256": added["gaiaSha256"],
                       "files": [added["archived"], *added["files"]]}, sort_keys=True) + "\n").encode()
    manifest = HERE / "ingressi-combinati.json"
    if manifest.exists():
        if manifest.read_bytes() != raw:
            raise ValueError("Manifest differs")
    else:
        with manifest.open("xb") as file:
            file.write(raw)
    manifest_pin = sha256(raw).hexdigest()
    script = BASE / "verifica.py"
    source = checked(script, VERIFIER).decode()
    source = once(source, 'manifest=json.loads(pinned(parent/"ingressi.json",pin))',
                  'manifest=json.loads(pinned(parent/("ingressi-combinati.json" if directory==EXPANSION else "ingressi.json"),pin))')
    source = once(source, 'require(manifest["gaiaSha256"]==CAT and len(manifest["files"])==4,"MANIFEST_SCOPE")',
                  'require(manifest["gaiaSha256"]==CAT and len(manifest["files"])==(18 if directory==CORE_NAME else 4),"MANIFEST_SCOPE")')
    source = once(source, 'key,leaf=row["root"],row["file"]',
                  'key,leaf=row["root"],row["file"]\n                entry_parent=ROOT/row["directory"] if directory==EXPANSION and "directory" in row else parent')
    source = once(source, '(parent/leaf).stat().st_size', '(entry_parent/leaf).stat().st_size')
    source = once(source, 'head=loader["fits"].getheader(parent/leaf)', 'head=loader["fits"].getheader(entry_parent/leaf)')
    source = once(source, '(key,"F656N",13410)', '(key,"F656N",15403 if directory==EXPANSION else 13410)')
    source = once(source, 'engine["load"](parent,key,target_ids,target_tracks,pam)',
                  'engine["load"](entry_parent,key,target_ids,target_tracks,pam)')
    source = once(source, 'ordered=sorted(visits,key=lambda key:visits[key]["date"])',
                  'ordered=sorted(visits,key=lambda key:(visits[key]["date"],key))')
    source = once(source, 'require(len(ordered)==len({row["date"] for row in visits.values()})==12,"VISIT_SCOPE")',
                  'require(len(ordered)==34 and len({row["date"] for row in visits.values()})==16,"VISIT_SCOPE")')
    source = once(source, 'for a,b in combinations(ordered,2):\n',
                  'for a,b in combinations(ordered,2):\n            if visits[a]["date"]==visits[b]["date"]:\n                continue\n')
    source = once(source, 'require(len(pairs)==66,"PAIR_COUNT")', 'require(len(pairs)==540,"PAIR_COUNT")')
    source = once(source, 'return dict(schema="BKL046_NGC6440_GAIA_MASK_SUPPORT_BOUND_V1"',
                  'return dict(schema="BKL046_NGC6440_GAIA_MASK_SUPPORT_BOUND_CROSS_PROGRAM_V1"')
    scope = {"__name__": "frozen_support", "__file__": str(script), "EXPANSION": HERE.name,
             "CORE_NAME": CORE.name}
    exec(compile(source, str(script), "exec"), scope)
    scope["ARCH"][CORE.name] = tools["PRIOR_INTAKE"]
    scope["ARCH"][HERE.name] = manifest_pin
    original_run_screen = scope["run_screen"]

    def bind(prior):
        screen = original_run_screen(prior)

        def verify(*args):
            result = screen(*args)
            pairs = {tuple(row["exposures"]): row for row in result["pairs"]}
            if any(pairs[tuple(row["exposures"])] != row for row in core["pairs"]):
                raise ValueError("Historical 420-pair replay differs")
            rows = [row for row in result["pairs"] if row["exposures"][1].startswith("idqe")]
            if sorted(row["exposures"] for row in rows) != plan["crossProgramPairs"]:
                raise ValueError("Computed cohort differs from frozen list")
            result["pairs"] = rows
            result["historicalPairsReplayed"] = len(core["pairs"])
            result["historicalReportSha256"] = tools["PRIOR_REPORT"]
            result["crossProgramPlanSha256"] = plan_pin
            result["crossProgramIntakeSha256"] = intake_pin
            return result
        return verify

    scope["run_screen"] = bind
    sys.argv = [sys.argv[0], str(report)]
    scope["main"]()
    raw = report.read_bytes()
    result = json.loads(raw)
    print(json.dumps({"historicalPairsReplayed": result["historicalPairsReplayed"],
                      "crossProgramPairs": len(result["pairs"]),
                      "eligible": sum(bool(r["potentiallySufficientVerificationClasses"]) for r in result["pairs"]),
                      "bestCleanZeroPoint": max(r["beforeProfileNumericalCuts"]["clean"][0]
                                                for r in result["pairs"]),
                      "sha256": sha256(raw).hexdigest()}))


if __name__ == "__main__":
    main()