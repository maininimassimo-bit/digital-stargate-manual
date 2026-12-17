"""Check CPU exposure for the actual SCM time window and summarize the replica result."""
import json
from pathlib import Path
import sys


def load(path):
    return json.loads(path.read_bytes())


def exposure(rows, begin_ns, end_ns):
    assert len(rows) >= 2 and rows[-1]["final"] and not any(row["final"] for row in rows[:-1])
    ordered = all(a["utcNs"] < b["utcNs"] and a["monoNs"] < b["monoNs"] and a["cpuNs"] <= b["cpuNs"]
                  for a, b in zip(rows, rows[1:]))
    assert ordered
    before = [row for row in rows if row["utcNs"] <= begin_ns]
    after = [row for row in rows if row["utcNs"] >= end_ns]
    if not before or not after:
        return None
    initial, final = before[-1], after[0]
    elapsed = final["monoNs"] - initial["monoNs"]
    assert elapsed > 0
    return dict(cpuShare=(final["cpuNs"] - initial["cpuNs"]) / elapsed,
                coveredSeconds=elapsed / 1e9, startSlackMs=(begin_ns - initial["utcNs"]) / 1e6,
                endSlackMs=(final["utcNs"] - end_ns) / 1e6)


def measure(folder):
    run = load(folder / "run.json")
    report = load(folder / "replica.txt")
    assert run["host"] == report["host"] == "DSG-SHARED" and run["replicaNonce"] == report["nonce"]
    assert run["workerCount"] == 2 and run["logicalProcessors"] == 4 and not run["forcedStops"] and not run["cleanupErrors"]
    assert run["daclProtectedVerified"] and run["directoryIdentity"]
    assert run["pixInsightRunning"] == run["servicesRemaining"] == 0
    evidence = []
    if run["readyMs"] is not None and run["terminalMs"] is not None:
        assert run["readyMs"] < run["terminalMs"]
        # Expand bounds because file times were reported in integer milliseconds.
        start, end = run["readyMs"] * 1_000_000, (run["terminalMs"] + 1) * 1_000_000
        for worker in (1, 2):
            rows = [json.loads(line) for line in (folder / f"worker-{worker}.jsonl").read_bytes().splitlines()]
            evidence.append(exposure(rows, start, end))
    exposures_verified = len(evidence) == 2 and all(row is not None and row["cpuShare"] >= .65 and
                            max(row["startSlackMs"], row["endSlackMs"]) <= 500 for row in evidence)
    qt = report["combinedQt"]
    passed = report["status"] == "PASSED"
    if passed:
        assert qt["retainedFixtureRelease"] and report["cleanupVerified"]
        assert qt["terminal"]["outcome"] == "SIGNED"
        assert qt["terminal"]["result"]["session"] == 0 and qt["terminal"]["result"]["restricted"]
        assert qt["terminal"]["result"]["vaultReads"] == 3
    assert report["productionServicesUnchanged"] and not report["admissionRequested"] and not report["pixInsightStarted"]
    return dict(run=run, replicaPassed=passed, exposuresVerified=exposures_verified, workerExposure=evidence,
                permitTiming=qt["terminal"]["timing"] if passed else [], scientificAdmission=False)


if __name__ == "__main__":
    root = Path(sys.argv[1])
    result = measure(root)
    with Path(sys.argv[2]).open("x", encoding="utf-8") as file:
        json.dump(result,file,sort_keys=True,indent=2)
    print(json.dumps({key:value for key,value in result.items() if key != "permitTiming"}))