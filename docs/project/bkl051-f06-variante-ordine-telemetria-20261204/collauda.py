"""Exercise a revised F06 roster with synthetic data without changing operative pins."""
from copy import deepcopy
import csv
from io import StringIO
from datetime import datetime,timezone
from hashlib import sha256
import json
from pathlib import Path
import sys
import tempfile

root,out,report_path=map(Path,sys.argv[1:])
pins={
    "audit":"688ce8e34c45c54ec3f9d62e7d0f0803129b43a85a8a8e28f011f7e27cf47a0d",
    "design":"e046eb411d3043e5d2ce1a5f615fbe6eff52e8d4eee00199ae06976555021333",
    "fixture":"ccc64b17ebfde968c30aa29885fd5deaa7fc9fc25d9ede1bf3eb00eb780a9f38",
    "bridge":"1b133f44afd2d62032549ac08095c01637939acf5d02753797b1b7f79bb9d4af",
}
def checked(path,key):
    blob=path.read_bytes()
    if sha256(blob).hexdigest()!=pins[key]:
        raise ValueError(f"Different content: {path.name}")
    return blob

audit=json.loads(checked(root/"BKL051-F06-identificabilita-ordine-acquisizione-20261204"/"riscontro-definitivo.json","audit"))
official_design=root/"BKL051-F06-confondimento-ordine-pausa-20261204"/"riscontro.json"
design0=json.loads(checked(official_design,"design"))["prospectiveDesign"]
design=deepcopy(design0)
changed=[]
for case in audit["sessions"]:
    session=case["session"]
    blocks=sorted((r for r in design["connectedBlocks"] if r["session"]==session),
                  key=lambda r:(r["block"],r["position"]))
    if len(blocks)!=16 or case["fullyEstimableRank"]["availableTreatmentCellDof"]!=7:
        raise ValueError("Missing supported candidate")
    for slot in case["illustrativeFullRankDurationFlips"]:
        row=blocks[slot-1]
        one={"D1":"D2","D2":"D1"}
        before=dict(priorDuration=row["priorDuration"],targetDuration=row["targetDuration"])
        row.update({name:one[value] for name,value in before.items()})
        if (row["priorDuration"]!=row["targetDuration"])!=(row["durationChange"]=="switch"):
            raise ValueError("Accidentally changed the switch arm")
        changed.append(dict(session=session,blockSequence=slot,before=before,
                            after={k:row[k] for k in before}))
if len(changed)!=8 or design0["connectionControls"]!=design["connectionControls"]:
    raise ValueError("Candidate changes outside the laboratory scope")
candidate=dict(schema="BKL051_F06_ORDER_CORRECTED_LAB_DESIGN_V1",operational=False,
               inputs=pins,imposesOrderAdjustmentForAnalysis=True,changes=changed,prospectiveDesign=design)
body=(json.dumps(candidate,indent=2,sort_keys=True,allow_nan=False)+"\n").encode()
candidate_file=out/"variante-solo-laboratorio.json"
if candidate_file.exists():
    if candidate_file.read_bytes()!=body:
        raise ValueError("Existing laboratory design differs")
else:
    with candidate_file.open("xb") as file:
        file.write(body)

bridge_dir=root/"BKL051-F06-telemetria-header-XISF-20261204"
bridge=bridge_dir/"incrocia.py"
checked(bridge,"bridge")
fixture_path=bridge_dir/"collauda.py"
source=checked(fixture_path,"fixture").decode().replace("\r\n","\n").split("\nchecked=app",1)[0]
for old,new in (
    ('design=json.loads(designfile.read_bytes())["prospectiveDesign"]','design=lab_design'),
    ('root=Path(tempfile.mkdtemp(prefix="DSG-F06-XISF-bridge-",dir=parent))','root=lab_scratch'),
):
    if source.count(old)!=1:
        raise ValueError("Pinned fixture input hooks changed")
    source=source.replace(old,new)

def expect(label,errors,operation):
    try:
        operation()
    except ValueError as exc:
        observed=str(exc)
        if observed not in errors:
            raise ValueError(f"{label}: {observed}") from exc
        return dict(case=label,observed=observed)
    raise ValueError(f"Undetected negative control: {label}")

scratch_parent=Path("C:/Users/DSGSetup/AppData/Local").resolve(strict=True)
with tempfile.TemporaryDirectory(prefix="DSG-F06-order-fixture-",dir=scratch_parent) as temp:
    scratch=Path(temp).resolve(strict=True)
    if scratch.parent!=scratch_parent:
        raise ValueError("Wrong laboratory workspace")
    bound={"__file__":str(fixture_path),"lab_design":design,"lab_scratch":scratch}
    exec(compile(source,str(fixture_path),"exec"),bound)
    app,intake,header=(bound[k] for k in ("app","intake","reader"))
    frames_dir,plan,sessions=(bound[k] for k in ("frames_dir","plan","sessions"))
    plan_file,telemetry=(bound[k] for k in ("plan_file","telemetry"))
    # The published production entry still requires the old pin. Pure checks are invoked
    # explicitly for laboratory validation, without rewriting the signed entry or its pins.
    negatives=[
        expect("unreviewed-design-at-frozen-entry",{"FROZEN_DESIGN_PIN"},
               lambda:app["run"](candidate_file,plan_file,telemetry,frames_dir)),
        expect("legacy-roster-on-corrected-telemetry",{"FRAME_DURATION_OR_SETTINGS"},
               lambda:intake["validate"](plan,sessions,design0)),
    ]
    outputs=intake["validate"](plan,sessions,design)
    records=outputs.pop("files")
    stream_checks={}
    for s in sessions:
        clock=datetime.fromisoformat(s["startUtc"]).astimezone(timezone.utc)
        for block in s["blocks"]:
            for row in (block["prior"],*block["frames"]):
                key=row["name"]
                if key in stream_checks:
                    raise ValueError("Duplicated laboratory frame")
                stream_checks[key]=app["crosscheck"](frames_dir,row,clock,5,header)
    if len(stream_checks)!=240 or len(records)!=240 or set(records)!=set(stream_checks):
        raise ValueError("Partial telemetry or header coverage")
    intake["verify_files"](frames_dir,records)
    if any(app["signature"]((frames_dir/name).lstat())!=v[2] for name,v in stream_checks.items()):
        raise ValueError("XISF file changed during verification")
    altered=deepcopy(sessions)
    temp_blocks=altered[0]["blocks"]
    temp_blocks[:2]=temp_blocks[1::-1]
    negatives.append(expect("reordered-blocks",{"SESSION_BLOCK_ORDER"},
                            lambda:intake["validate"](plan,altered,design)))
    shifted=deepcopy(sessions[0]["blocks"][0]["prior"])
    shifted["startMs"]+=20
    clock=datetime.fromisoformat(sessions[0]["startUtc"]).astimezone(timezone.utc)
    negatives.append(expect("clock-header-mismatch",{"HEADER_BRIDGE_CLOCK_ALIGNMENT"},
                            lambda:app["crosscheck"](frames_dir,shifted,clock,5,header)))
    changed_records=dict(records)
    changed_records[next(iter(changed_records))]="0"*64
    negatives.append(expect("wrong-XISF-byte-stream",{"ORIGINAL_DIGEST_OR_IDENTITY"},
                            lambda:intake["verify_files"](frames_dir,changed_records)))
    source_binder=root/"BKL051-F06-catena-originali-acquisizione-20261204"/"lega-originali.py"
    source_pin="eb54a2daa010ff78e3250e45b8cdc5ce0d7240bcb3d8530974871a123bb25668"
    binder=app["module"](source_binder,source_pin)
    roster_csv=binder["ROSTER"].read_bytes()
    if sha256(roster_csv).hexdigest()!=binder["ROSTER_SHA"]:
        raise ValueError("Pinned capture roster changed")
    old_map=binder["join_slots"](roster_csv,sessions)
    base=list(csv.DictReader(StringIO(roster_csv.decode("utf-8-sig"))))
    by_changed={(str(v["session"]),str(v["blockSequence"])):v for v in changed}
    csv_output=StringIO(newline="")
    writer=csv.DictWriter(csv_output,fieldnames=base[0].keys(),lineterminator="\n")
    writer.writeheader()
    for row in base:
        difference=by_changed.get((row["session"],row["blockSequence"]))
        revised=dict(row)
        if difference:
            field="priorDuration" if row["frame"]=="0" else "targetDuration"
            if row["durationLabel"]!=difference["before"][field]:
                raise ValueError("Original roster duration does not match design")
            revised["durationLabel"]=difference["after"][field]
        writer.writerow(revised)
    lab_roster=csv_output.getvalue().encode()
    file=out/"sequenza-solo-laboratorio.csv"
    if file.exists():
        if file.read_bytes()!=lab_roster:
            raise ValueError("Existing laboratory CSV differs")
    else:
        with file.open("xb") as f:
            f.write(lab_roster)
    altered_rows=list(csv.DictReader(StringIO(lab_roster.decode())))
    if sum(one!=two for one,two in zip(base,altered_rows,strict=True))!=48:
        raise ValueError("Unexpected number of changed slot durations")
    index={(int(row["session"]),int(row["blockSequence"]),int(row["frame"])):row for row in altered_rows}
    for session in sessions:
        for i,b in enumerate(session["blocks"],1):
            for j,frame in enumerate((b["prior"],*b["frames"])):
                r=index[session["session"],i,j]
                if r["blockId"]!=b["id"] or plan["durationsMs"][r["durationLabel"]]!=frame["exposureMs"]:
                    raise ValueError("Candidate slots disagree with the XISF telemetry")
    if len(index)!=240 or len(old_map)!=240:
        raise ValueError("Incomplete laboratory CSV")
    negatives.append(expect("candidate-roster-at-frozen-identity-binder",{"CAPTURE_ROSTER_PIN"},
                            lambda:binder["join_slots"](lab_roster,sessions)))
    sources=scratch/"sources"
    sources.mkdir()
    contents={"camera-attestation.original":"fixture camera"}
    for index in (1,2):
        contents[f"session-{index}-acquisition.original"]=f"fixture log {index}"
        contents[f"session-{index}-clock.original"]=f"fixture clock {index}"
    for name,value in contents.items():
        (sources/name).write_bytes(value.encode())
    source_records=binder["bind_sources"](plan,sessions,sources)
    wrong_log=sources/"session-1-acquisition.original"
    wrong_log.write_bytes(contents["session-2-acquisition.original"].encode())
    negatives.append(expect("swapped-source-log",{"SOURCE_HASH"},lambda:binder["bind_sources"](plan,sessions,sources)))
    wrong_log.write_bytes(contents[wrong_log.name].encode())
    if source_records!=binder["bind_sources"](plan,sessions,sources):
        raise ValueError("Original fixture sources changed")
    ledger=[{name:items[0]} for name,items in sorted(stream_checks.items())]
    maximum=max(items[1] for items in stream_checks.values())
    result=dict(schema="BKL051_F06_ORDER_CORRECTED_ROSTER_FIXTURE_V1",inputs=pins,
                candidateSha256=sha256(body).hexdigest(),checkedHeaders=len(ledger),checkedByteStreams=len(records),
                deterministicHeaderLedgerSha256=sha256(json.dumps(ledger,sort_keys=True).encode()).hexdigest(),
                maximumHeaderStartErrorMs=maximum,changedBlocks=len(changed),negativeControls=negatives,
                laboratoryCsvSha256=sha256(lab_roster).hexdigest(),slotsWithNewDurations=48,
                checkedSourceFixtures=len(source_records),sourceBinderSha256=source_pin,
                originalCsvSha256=binder["ROSTER_SHA"],
                actualCameraAcquisition=False,scope="laboratory sparse XISF files only",
                productionPinsChanged=False,pixInsightStarted=False,nativeAdmissionRequested=False)
with report_path.open("x", encoding="utf-8",newline="\n") as f:
    print(json.dumps(result,indent=2,sort_keys=True,allow_nan=False),file=f)
