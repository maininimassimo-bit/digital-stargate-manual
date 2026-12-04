"""Exercise the 336-frame reconnect design with pinned readers on synthetic XISF only."""
from copy import deepcopy
from datetime import datetime,timedelta,timezone
from hashlib import sha256
import json
from pathlib import Path
import sys
import tempfile

root,work,runtime,out=map(Path,sys.argv[1:])
sys.path.insert(0,str(runtime))
import numpy as np

def require(test,code):
    if not test:
        raise ValueError(code)

def checked(path,pin):
    blob=path.read_bytes()
    require(sha256(blob).hexdigest()==pin,"F06_EXTENDED_SOURCE_PIN")
    return blob

pins=dict(reconnectAudit="246323da9adffacf0ad75d5a8872511420d939543d1e0345947f24c468e46e16",
          orderVariant="caf2bdba2d8e59496ac706b870520e0ef46c820b2902f19498025457a819dd56",
          fixture="ccc64b17ebfde968c30aa29885fd5deaa7fc9fc25d9ede1bf3eb00eb780a9f38",
          bridge="1b133f44afd2d62032549ac08095c01637939acf5d02753797b1b7f79bb9d4af")
previous=root/"BKL051-F06-variante-ordine-telemetria-20261204"
laboratory=json.loads(checked(previous/"variante-solo-laboratorio.json",pins["orderVariant"]))
audit_path=root/"BKL051-F06-riconnessione-deriva-20261204"/"riscontro.json"
audit=json.loads(checked(audit_path,pins["reconnectAudit"]))
require(not laboratory["operational"] and not audit["examplesAreOperational"],"F06_EXTENDED_LAB_SCOPE")
design=deepcopy(laboratory["prospectiveDesign"])
new_controls=[]
for report in audit["pairedResults"]:
    session=report["session"]
    template=report["sixPairExample"]
    for index,(pair,gap) in enumerate(zip(template["plan"],template["syntheticGapDifferencesMs"],strict=True),1):
        duration,dir_=pair
        require(dir_ in (-1,1),"F06_EXTENDED_DIRECTION")
        arms=("remain_connected","reconnect") if dir_==1 else ("reconnect","remain_connected")
        for arm in arms:
            new_controls.append(dict(session=session,pair=index,duration=duration,arm=arm,
                                     syntheticGapDeltaMs=gap,framesAtTarget=5))
require(len(new_controls)==24 and len(design["connectedBlocks"])==32,"F06_EXTENDED_CARDINALITY")
candidate=dict(schema="BKL051_F06_EXTENDED_RECONNECT_LAB_DESIGN_V1",operational=False,
               sourcePins=pins,connected=design["connectedBlocks"],reconnect=new_controls,
               realTimingParameters=None)
document=(json.dumps(candidate,indent=2,sort_keys=True,allow_nan=False)+"\n").encode()
candidate_file=work/"variante-336-solo-laboratorio.json"
if candidate_file.exists():
    require(candidate_file.read_bytes()==document,"F06_EXTENDED_EXISTING_DESIGN")
else:
    with candidate_file.open("xb") as f:
        f.write(document)
bridge=root/"BKL051-F06-telemetria-header-XISF-20261204"/"incrocia.py"
checked(bridge,pins["bridge"])
fixture_path=bridge.with_name("collauda.py")
source=checked(fixture_path,pins["fixture"]).decode().replace("\r\n","\n").split("\nroster=intake",1)[0]
old='root=Path(tempfile.mkdtemp(prefix="DSG-F06-XISF-bridge-",dir=parent))'
require(source.count(old)==1,"F06_EXTENDED_FIXTURE_HOOK")
source=source.replace(old,"root=lab_scratch")

def expect(label,code,func):
    try:
        func()
    except ValueError as exc:
        require(str(exc)==code,f"F06_EXTENDED_NEGATIVE:{label}:{exc}")
        return dict(case=label,observed=code)
    raise ValueError(f"F06_EXTENDED_NEGATIVE_MISSED:{label}")

def census(lab_plan,lab_design):
    require(lab_design is candidate,"F06_EXTENDED_DESIGN_OBJECT")
    # Keep the original census for settings and connected-block identities.
    baseline=legacy_intake["census"](lab_plan,design)
    roster={key:row for key,row in baseline.items() if "gap" in row}
    for control in new_controls:
        key=f'{control["session"]}:connection:{control["pair"]}:{control["duration"]}:{control["arm"]}'
        require(key not in roster,"F06_EXTENDED_PAIR_ID")
        roster[key]=control
    require(len(roster)==56,"F06_EXTENDED_CARDINALITY")
    for session in (1,2):
        subset=[r for r in new_controls if r["session"]==session]
        require(len(subset)==12,"F06_EXTENDED_SESSION_PAIR_COUNT")
        for i in range(1,7):
            pair=[r for r in subset if r["pair"]==i]
            require(len(pair)==2 and len({r["duration"] for r in pair})==1 and
                    {r["arm"] for r in pair}=={"reconnect","remain_connected"},"F06_EXTENDED_PAIR_COMPLETENESS")
        require(all(sum(r["duration"]==d and r["arm"]==arm for r in subset)==3
                    for d in ("D1","D2") for arm in ("reconnect","remain_connected")),"F06_EXTENDED_BALANCE")
    return roster

def verify_continuity(sessions):
    for session in sessions:
        previous=None
        for block in session["blocks"]:
            old=block["prior"]["connectionId"]
            if previous is not None:
                require(old==previous,"F06_EXTENDED_CONNECTION_CONTINUITY")
            previous=block["frames"][-1]["connectionId"]

def assess_timing_matrix(sessions,roster):
    checks=[]
    for session in sessions:
        rows=[b for b in session["blocks"] if "pair" in roster[b["id"]]]
        times=[block["frames"][0]["startMs"] for block in rows]
        midpoint=(min(times)+max(times))/2
        scale=max(times)-min(times)
        matrix=[]
        gaps=[]
        for i in range(0,len(rows),2):
            lo,hi=rows[i:i+2]
            meta=roster[hi["id"]]
            r,c=((lo,hi) if roster[lo["id"]]["arm"]=="reconnect" else (hi,lo))
            rt,ct=[(b["frames"][0]["startMs"]-midpoint)/scale for b in (r,c)]
            gap_r,gap_c=[b["frames"][0]["startMs"]-b["prior"]["endMs"] for b in (r,c)]
            diff=gap_r-gap_c
            require(diff==meta["syntheticGapDeltaMs"],"F06_EXTENDED_GAP_SIGN")
            matrix.append([int(meta["duration"]=="D1"),int(meta["duration"]=="D2"),rt-ct,rt*rt-ct*ct,diff/25])
            gaps.append(diff)
        require(len(matrix)==6,"F06_EXTENDED_MATRIX_SIZE")
        X=np.asarray(matrix,dtype=float)
        require(np.linalg.matrix_rank(X)==5,"F06_EXTENDED_NO_TIMING_RANK")
        known=np.array([.7,-.35,.1,.4,.5])
        solved=np.linalg.lstsq(X,X@known,rcond=None)[0]
        error=float(np.max(np.abs(known-solved)))
        require(error<1e-10,"F06_EXTENDED_TIMING_CONTROL")
        checks.append(dict(session=session["session"],rank=5,pairs=6,residualDegreesOfFreedom=1,
                           fixtureGapDifferencesMs=gaps,columnNormalizedCondition=float(np.linalg.cond(X/np.linalg.norm(X,axis=0))),
                           maxSyntheticCoefficientError=error))
    return checks

scratch_parent=Path("C:/Users/DSGSetup/AppData/Local").resolve(strict=True)
with tempfile.TemporaryDirectory(prefix="DSG-F06-336-lab-",dir=scratch_parent) as temp:
    scratch=Path(temp).resolve(strict=True)
    require(scratch.parent==scratch_parent,"F06_EXTENDED_WRONG_SCRATCH")
    fixture={"__file__":str(fixture_path),"lab_scratch":scratch}
    exec(compile(source,str(fixture_path),"exec"),fixture)
    legacy_intake=fixture["intake"]
    app,header,plan,frames_dir,make=(fixture[k] for k in ("app","reader","plan","frames_dir","fixture"))
    # Load a distinct test-only copy of the exact verifier. Only its census is
    # supplied by this harness, in memory, for the pinned synthetic candidate.
    lab_intake=app["module"](app["INTAKE"],app["INTAKE_PIN"])
    lab_intake["census"]=census
    roster=census(plan,candidate)
    sessions=[]
    for session in (1,2):
        blocks=[]
        tick=1000
        clock=datetime(2026,3,session,19,tzinfo=timezone.utc)
        link_id=f"fixture-{session}-link-0"
        for key,row in roster.items():
            if row["session"]!=session:
                continue
            before,target=(row["priorDuration"],row["targetDuration"]) if "gap" in row else (row["duration"],)*2
            old=link_id
            rec=row.get("arm")=="reconnect"
            if rec:
                link_id=f"fixture-{session}-link-{len(blocks)+1}"
            def write(t,label,connection):
                return make(f"F06-LAB-{session}-{len(blocks)+1:02d}-{t:06d}.xisf",t,label,connection,clock)
            prior=write(tick,before,old)
            gap=plan["gapsMs"][row.get("gap","connection")][0]+200
            if rec:
                gap+=row["syntheticGapDeltaMs"]
            cursor=prior["endMs"]+gap
            transition=dict(connectMs=prior["endMs"]+500,readyMs=cursor-100) if rec else dict(connectMs=None,readyMs=None)
            frames=[]
            for _ in range(5):
                frame=write(cursor,target,link_id)
                frames.append(frame)
                cursor=frame["endMs"]+5
            blocks.append(dict(id=key,prior=prior,connection=transition,frames=frames))
            tick=cursor+100
        sessions.append(dict(session=session,startUtc=clock.isoformat(),
                             endUtc=(clock+timedelta(hours=1)).isoformat(),
                             acquisitionLogSha256=sha256(f"fixture log {session}".encode()).hexdigest(),
                             clockAlignmentAttestationSha256=sha256(f"fixture clock {session}".encode()).hexdigest(),
                             cameraIdentityAttestationSha256=plan["cameraIdentityAttestationSha256"],
                             blocks=blocks))
    verify_continuity(sessions)
    raw=lab_intake["validate"](plan,sessions,candidate)
    records=raw.pop("files")
    require(len(records)==336 and raw["blocks"]==56,"F06_EXTENDED_WRONG_FRAME_COUNT")
    checked_streams={}
    for session in sessions:
        clock=datetime.fromisoformat(session["startUtc"]).astimezone(timezone.utc)
        for block in session["blocks"]:
            for row in (block["prior"],*block["frames"]):
                checked_streams[row["name"]]=app["crosscheck"](frames_dir,row,clock,5,header)
    require(set(checked_streams)==set(records),"F06_EXTENDED_STREAMS")
    legacy_intake["verify_files"](frames_dir,records)
    require(all(app["signature"]((frames_dir/name).lstat())==entry[2] for name,entry in checked_streams.items()),
            "F06_EXTENDED_STREAM_CHANGED")
    timing=assess_timing_matrix(sessions,roster)
    reasons=[]
    flat={"connectedBlocks":candidate["connected"],"connectionControls":candidate["reconnect"]}
    legacy_census=legacy_intake["census"](plan,flat)
    require(len(legacy_census)==40 and len(roster)-len(legacy_census)==16,"F06_EXTENDED_LEGACY_COLLISION")
    reasons.append(expect("extended-telemetry-at-legacy-validation","SESSION_BLOCK_ORDER",
                          lambda:legacy_intake["validate"](plan,sessions,flat)))
    plan_file,telemetry=scratch/"plan.json",scratch/"telemetry.json"
    plan_file.write_text(json.dumps(plan))
    telemetry.write_text(json.dumps(sessions))
    reasons.append(expect("extended-design-at-frozen-bridge","FROZEN_DESIGN_PIN",
                          lambda:app["run"](candidate_file,plan_file,telemetry,frames_dir)))
    altered=deepcopy(sessions)
    altered[0]["blocks"][16],altered[0]["blocks"][17]=altered[0]["blocks"][17],altered[0]["blocks"][16]
    reasons.append(expect("swapped-pair-block","SESSION_BLOCK_ORDER",
                          lambda:lab_intake["validate"](plan,altered,candidate)))
    altered=deepcopy(sessions)
    altered[0]["blocks"][1]["prior"]["connectionId"]="unexpected-fixture-link"
    reasons.append(expect("cross-block-link-change","F06_EXTENDED_CONNECTION_CONTINUITY",
                          lambda:verify_continuity(altered)))
    altered=deepcopy(sessions)
    altered[0]["blocks"][16]["frames"][0]["startMs"]+=1
    reasons.append(expect("changed-recorded-gap","F06_EXTENDED_GAP_SIGN",
                          lambda:assess_timing_matrix(altered,roster)))
    index=[(k,v[0]) for k,v in sorted(checked_streams.items())]
    response=dict(schema="BKL051_F06_EXTENDED_RECONNECT_INTAKE_FIXTURE_V1",pins=pins,
                  candidateSha256=sha256(document).hexdigest(),telemetry=raw,headerCount=len(checked_streams),
                  byteStreamCount=len(records),continuityTestPassed=True,timingMatrix=timing,
                  legacyCensusUniqueBlockCount=len(legacy_census),extendedCensusUniqueBlockCount=len(roster),
                  headerLedgerSha256=sha256(json.dumps(index).encode()).hexdigest(),negativeControls=reasons,
                  realCameraAcquired=False,officialValidatorsChanged=False,pixInsightStarted=False,
                  nativeAdmissionRequested=False,scientificClosures=0)
with out.open("x", encoding="utf-8",newline="\n") as f:
    print(json.dumps(response,indent=2,sort_keys=True,allow_nan=False),file=f)
