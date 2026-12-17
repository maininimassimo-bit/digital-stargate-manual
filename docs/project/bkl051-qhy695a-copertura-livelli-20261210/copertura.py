"""Reconcile the measured levels of both photon-transfer sessions with the pinned pilot."""

import argparse
from hashlib import sha256
import json
import math
from pathlib import Path
import runpy
import sys


ROOT = Path(__file__).resolve().parent
ANALYSIS = ROOT.parent / "BKL051-QHY695A-Analisi-Photon-Transfer-20261209"
PLAN_SHA = "44a603b36406f68661aab68737109b2a62cebad40e0cf0ea3abe6a817de1a01e"
ANALYSIS_PINS = {
    "analizza.py": "f75ba26cee2abc7267ead1799a07d5c435bbf983a2d936b06cc895a429da008e",
    "misura.py": "9c733d7af3e436e809606dbaa4edb16c3aa781665fa738bc7fc55ec8b25d4add",
}
REGIONS = ("full", "centralHalfEachAxis")


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def bins(targets):
    limits = [(left+right)/2 for left, right in zip(targets[:-1], targets[1:], strict=True)]
    lower = max(0, targets[0]-(targets[1]-targets[0])/2)
    upper = min(1, targets[-1]+(targets[-1]-targets[-2])/2)
    boundaries = [lower,*limits,upper]
    return list(zip(boundaries[:-1], boundaries[1:], strict=True))


def reconcile(result, pilot, plan):
    need(result.get("schema")=="BKL051_QHY695A_PHOTON_TRANSFER_OBSERVATION_V1" and
         result.get("planSha256")==PLAN_SHA and pilot.get("planSha256")==PLAN_SHA and
         pilot.get("schema")=="BKL051_QHY695A_PILOT_TIMES_V1" and pilot.get("verifiedFITS",0)>=24,
         "PHOTON_TRANSFER_SCOPE")
    targets = plan["targetFractionsOfMeasuredNetSaturation"]
    expected_count = (len(targets)*(plan["lightFramesPerLevel"]+plan["matchedDarkFramesPerLevel"])
                      +plan["shortestDarkFramesPerSession"])*plan["independentSessions"]
    need(result["verifiedFITS"]==expected_count and len(result["sessions"])==plan["independentSessions"],
         "PHOTON_TRANSFER_ROSTER")
    sessions = []
    for session in result["sessions"]:
        region_result = {}
        need(len(session["levelPairs"])==len(targets), "PHOTON_TRANSFER_LEVELS")
        for region in REGIONS:
            proposal, measurement = pilot["proposals"][region], session["regions"][region]
            ceiling, linear_limit = proposal["observedPlateauAdu"], proposal["lastLinearSignalAdu"]
            need(math.isfinite(ceiling) and math.isfinite(linear_limit) and 0<linear_limit<ceiling and
                 [row["targetFraction"] for row in proposal["exposures"]]==targets and
                 [row["targetFraction"] for row in measurement["points"]]==targets, "PHOTON_TRANSFER_PILOT_LEVELS")
            issues, levels = [], []
            if measurement["fitIneligibleReasons"]:
                issues.append("PHOTON_TRANSFER_FIT_INELIGIBLE")
            for target, bounds, point, pairs in zip(targets,bins(targets),measurement["points"],
                                                   session["levelPairs"],strict=True):
                net = point["signalAdu"]
                readings = pairs["regions"][region]
                need(len(readings)==2 and math.isfinite(net) and
                     all(math.isfinite(row[key]) for row in readings
                         for key in ("signalAdu","flatDifferenceMeanAdu","darkDifferenceMeanAdu")),
                     "PHOTON_TRANSFER_BAD_MEASUREMENT")
                need(math.isclose(net, sum(row["signalAdu"] for row in readings)/2,
                                  rel_tol=1e-12, abs_tol=1e-12), "PHOTON_TRANSFER_POINT_PAIR_MISMATCH")
                normalized = net/ceiling
                levels.append({"targetFraction":target,"measuredFraction":normalized,
                    "closestBinMatches":bounds[0]<=normalized<bounds[1],"withinPilotLinearRange":0<net<=linear_limit,
                    "worstPairDifferenceVsNet":max(abs(row["flatDifferenceMeanAdu"]-row["darkDifferenceMeanAdu"])
                                                  for row in readings)/net if net>0 else None})
            if not all(row["closestBinMatches"] for row in levels):
                issues.append("PHOTON_TRANSFER_LEVEL_COVERAGE_UNVERIFIED")
            if not all(row["withinPilotLinearRange"] for row in levels):
                issues.append("PHOTON_TRANSFER_OUTSIDE_PILOT_LINEAR_RANGE")
            region_result[region] = {"issues":issues,"levels":levels}
        sessions.append(region_result)
    return {"schema":"BKL051_QHY695A_PHOTON_TRANSFER_COVERAGE_V1","expectedFITS":expected_count,"sessions":sessions,
            "coverageConfirmedForReview":all(not row["issues"] for rows in sessions for row in rows.values()),
            "scientificClosure":False,"nativeExecutions":0}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("directory","manifest","plan","pilot","output"):
        parser.add_argument(name,type=Path)
    parser.add_argument("--camera-id-sha256",required=True)
    parser.add_argument("--pilot-sha256",required=True)
    args = parser.parse_args()
    pilot_raw, plan_raw = args.pilot.read_bytes(), args.plan.read_bytes()
    need(sha256(pilot_raw).hexdigest()==args.pilot_sha256 and sha256(plan_raw).hexdigest()==PLAN_SHA, "PHOTON_TRANSFER_PINS")
    for name, pin in ANALYSIS_PINS.items():
        need(sha256((ANALYSIS/name).read_bytes()).hexdigest()==pin, "PHOTON_TRANSFER_ANALYSER_PIN")
    sys.path.insert(0,str(ANALYSIS))
    analyser = runpy.run_path(str(ANALYSIS/"analizza.py"))
    observation = analyser["analyse"](args.directory,args.manifest.read_bytes(),plan_raw,args.camera_id_sha256)
    coverage = reconcile(observation,json.loads(pilot_raw),json.loads(plan_raw))
    coverage.update(pilotSha256=args.pilot_sha256, acquisitionManifestSha256=observation["manifestSha256"])
    with args.output.open("x", encoding="utf-8", newline="\n") as out:
        out.write(json.dumps({"coverage":coverage,"observation":observation},indent=2,
                             sort_keys=True,allow_nan=False)+"\n")


if __name__ == "__main__":
    main()
