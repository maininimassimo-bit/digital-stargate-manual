"""Compare the F06 candidate's historic frame footprint with available storage."""
from collections import Counter
import csv
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
import shutil
import sys

ROSTER="bb0c70914abf350a5f6918fd23da53dbda730a383021027a6423949e4960331d"
ORACLE="d5a9141a77211252b7082eacb20f9116e769a669e493ee5de4a64f1bdfca0f7b"
MEASUREMENT_PATHS={
    "localRuntimeO":"O:/",
    "guestKRoot":"K:/",
    "projectWorkInGuest":"K:/DigitalStarGate/BKL051/work",
    "workShareRoot":"\\\\172.30.246.1\\DSG-K-Work$\\",
    "dedicatedPermanentShareRoot":"\\\\172.30.246.1\\DSG-K-BKL051-Permanent$\\",
}


def pinned(path,digest):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=digest:
        raise ValueError(f"{path.name}: pin differs")
    return raw


def plan(root):
    roster=pinned(root/"BKL051-F06-roster-288-revisione-20261205/candidata.csv",ROSTER)
    rows=list(csv.DictReader(StringIO(roster.decode("utf-8-sig"))))
    assert len(rows)==len({r["expectedLeaf"] for r in rows})==288
    sessions=Counter(r["session"] for r in rows)
    assert sorted(sessions.values())==[144,144]
    proof=json.loads(pinned(root/"BKL051-serie00-01-ricerca-mappe-20261206/riferimenti.json",ORACLE))
    seen=[frame["byteLength"] for series in proof["series"] for frame in series["originalInputFiles"]]
    assert len(seen)==20 and len(set(seen))==1
    frame=seen[0]
    return dict(rosterSha256=ROSTER,historicalFileLengthEvidenceSha256=ORACLE,slots=len(rows),
                slotsPerSession=dict(sessions),historicalFramesMeasured=len(seen),historicalFileBytesEach=frame,
                oneSessionFilesOnlyBytes=144*frame,oneCampaignFilesOnlyBytes=288*frame,
                twoCampaignCopiesFilesOnlyBytes=576*frame)


def main(root,out):
    expected=plan(root)
    observed={}
    for name,address in MEASUREMENT_PATHS.items():
        usage=shutil.disk_usage(address)
        observed[name]=dict(capacityBytes=usage.total,freeBytes=usage.free)
    a=observed["projectWorkInGuest"]
    assert a["capacityBytes"]==observed["workShareRoot"]["capacityBytes"]
    assert a["capacityBytes"]==observed["dedicatedPermanentShareRoot"]["capacityBytes"]
    same_device=Path(MEASUREMENT_PATHS["projectWorkInGuest"]).stat().st_dev==Path(MEASUREMENT_PATHS["workShareRoot"]).stat().st_dev
    archive_device=Path(MEASUREMENT_PATHS["dedicatedPermanentShareRoot"]).stat().st_dev==Path(MEASUREMENT_PATHS["workShareRoot"]).stat().st_dev
    local=observed["localRuntimeO"]["freeBytes"]
    result=dict(schema="BKL051_F06_STORAGE_CAPACITY_FOR_288_CANDIDATE_V1",
                **expected,observed=observed,workDriveAndUncSameDevice=same_device,
                workAndDedicatedPermanentSharesSameDevice=archive_device,
                localRuntimeMarginForSingleCampaignBytes=local-expected["oneCampaignFilesOnlyBytes"],
                localRuntimeMarginForTwoCopiesBytes=local-expected["twoCampaignCopiesFilesOnlyBytes"],
                measuresHistoricalSizeScenarioWithoutMetadata=True,
                futureFileSizeGuaranteed=False,physicalCapturePerformed=False,writeAccessTested=False,
                productionConfigurationChanged=False,admissionRequested=False)
    with out.open("x",encoding="utf-8",newline="\n") as f:
        f.write(json.dumps(result,indent=2,allow_nan=False)+"\n")
    print(json.dumps(result))


if __name__=="__main__":
    main(*map(Path,sys.argv[1:]))
