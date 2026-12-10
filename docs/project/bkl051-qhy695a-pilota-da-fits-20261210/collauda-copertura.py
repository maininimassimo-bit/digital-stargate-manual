"""Verify that a successful photon-transfer fit does not conceal missing levels."""

import json
import runpy

from copertura import ANALYSIS, PLAN_SHA, REGIONS, ROOT, reconcile


PLAN = json.loads((ROOT.parent/"BKL051-QHY695A-Piano-Acquisizione-Gain-20261209/piano.json").read_bytes())
TARGETS = PLAN["targetFractionsOfMeasuredNetSaturation"]
FIT = runpy.run_path(str(ANALYSIS/"misura.py"))["fit"]
PLATEAU = 60000


def pilot(last=51000):
    return {"schema":"BKL051_QHY695A_PILOT_TIMES_V1","planSha256":PLAN_SHA,"verifiedFITS":40,
            "proposals":{name:{"observedPlateauAdu":PLATEAU,"lastLinearSignalAdu":last,
                "exposures":[{"targetFraction":target} for target in TARGETS]} for name in REGIONS}}


def acquisition(first, second):
    sessions = []
    for fractions in (first,second):
        levels = [{"regions":{name:[{"signalAdu": fraction*PLATEAU,"varianceAdu2":2.4*fraction*PLATEAU,
                    "flatDifferenceMeanAdu":1.0,"darkDifferenceMeanAdu":0.0} for _ in range(2)]
                             for name in REGIONS}, "endpointSeen":False} for fraction in fractions]
        minimum = [{"regions":{name:{"temporalVarianceAdu2":144} for name in REGIONS},"endpointSeen":False}
                   for _ in range(4)]
        sessions.append({"levelPairs":levels,"regions":FIT(levels,minimum,TARGETS)})
    return {"schema":"BKL051_QHY695A_PHOTON_TRANSFER_OBSERVATION_V1","planSha256":PLAN_SHA,"verifiedFITS":208,
            "sessions":sessions}


valid = acquisition(TARGETS,TARGETS)
report = reconcile(valid,pilot(),PLAN)
assert report["coverageConfirmedForReview"]
assert all(len(row["levels"])==12 for session in report["sessions"] for row in session.values())
clustered = acquisition([0.45+0.001*i for i in range(len(TARGETS))],TARGETS)
assert abs(clustered["sessions"][0]["regions"]["full"]["freeSlopeAduPerElectron"]-2.4)<1e-10
missing = reconcile(clustered,pilot(),PLAN)
assert not missing["coverageConfirmedForReview"]
assert missing["sessions"][0]["full"]["issues"]==["PHOTON_TRANSFER_LEVEL_COVERAGE_UNVERIFIED"]
assert missing["sessions"][1]["full"]["issues"]==[]
outside = reconcile(valid,pilot(47000),PLAN)
assert outside["sessions"][0]["full"]["issues"]==["PHOTON_TRANSFER_OUTSIDE_PILOT_LINEAR_RANGE"]
try:
    reconcile({**valid,"verifiedFITS":207},pilot(),PLAN)
except ValueError as error:
    assert str(error)=="PHOTON_TRANSFER_ROSTER"
else:
    raise AssertionError("Incomplete observation was accepted")
print(json.dumps({"fullCoverageVerified":True,"fitStillSucceededWithClusteredSignals":True,
                  "clusteredSignalCoverageRejected":True,"abovePilotLinearRangeRejected":True,
                  "incompleteRosterRejected":True,"synthetic":True,"eagleFITSVerified":0,
                  "scientificClosure":False,"nativeExecutions":0},sort_keys=True))
