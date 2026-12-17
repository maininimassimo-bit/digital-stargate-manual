"""Exercise the review verifier with 288 complete sparse XISF fixtures."""
import copy
import csv
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
import runpy
import sys
import tempfile

tool_path, legacy_path, roster_path, scratch, output = map(Path,sys.argv[1:])
tool=runpy.run_path(str(tool_path))
raw=legacy_path.read_bytes()
assert sha256(raw).hexdigest()=="ccc64b17ebfde968c30aa29885fd5deaa7fc9fc25d9ede1bf3eb00eb780a9f38"
code=raw.decode()
header,_,tail=code.partition("here=Path(__file__).parent")
setup=tail[tail.index("settings=dict"):tail.index("parent=Path")]
fixture=tail[tail.index("def fixture"):tail.index("roster=intake")]
app=tool["load"](legacy_path.with_name("incrocia.py"),tool["BRIDGE_PIN"])
intake=app["module"](app["INTAKE"],app["INTAKE_PIN"])
roster=list(csv.DictReader(StringIO(roster_path.read_text(encoding="utf-8"))))
with tempfile.TemporaryDirectory(prefix="F06-288-fixture-",dir=scratch.resolve(strict=True)) as temp:
    root=Path(temp)
    frames_dir=root/"originals"
    frames_dir.mkdir()
    sources=root/"sources"
    sources.mkdir()
    scope={"app":app,"frames_dir":frames_dir}
    exec(compile(header+setup+fixture,str(legacy_path),"exec"),scope)
    plan=scope["plan"]
    date,zone,delta=(scope[name] for name in ("datetime","timezone","timedelta"))
    def source(name, data):
        (sources/name).write_bytes(data)
        return sha256(data).hexdigest()
    plan["cameraIdentityAttestationSha256"]=source("camera-attestation.original",b"fixture camera")
    sessions=[]
    for label in (1,2):
        groups={}
        for slot in roster:
            if slot["session"]==str(label):
                groups.setdefault(slot["blockId"],[]).append(slot)
        clock=date(2026,3,label,19,tzinfo=zone.utc)
        now=1000
        blocks=[]
        for bid, slots in groups.items():
            items=[]
            old=f"fixture-{label}"
            reconnect=slots[1]["connectionArm"]=="reconnect"
            new=f"{old}-changed" if reconnect else old
            for index, slot in enumerate(slots):
                if index==1:
                    now+=plan["gapsMs"][slot["gapLabel"] or "connection"][0]+95
                name=f"original-{label}-{int(slot['reviewOrder']):03d}.xisf"
                item=scope["fixture"](name,now,slot["durationLabel"],old if index==0 else new,clock)
                items.append(item)
                now=item["endMs"]+5
            transition={"connectMs":items[0]["endMs"]+1,"readyMs":items[1]["startMs"]-1} if reconnect else {
                "connectMs":None,"readyMs":None}
            blocks.append({"id":bid,"prior":items[0],"frames":items[1:],"connection":transition})
        sessions.append({"session":label,"startUtc":clock.isoformat(),"endUtc":(clock+delta(hours=1)).isoformat(),
                         "cameraIdentityAttestationSha256":plan["cameraIdentityAttestationSha256"],
                         "acquisitionLogSha256":source(f"session-{label}-acquisition.original",f"fixture log {label}".encode()),
                         "clockAlignmentAttestationSha256":source(f"session-{label}-clock.original",f"fixture clock {label}".encode()),
                         "blocks":blocks})
    plan_path, log_path = root/"plan.json", root/"log.json"
    plan_path.write_text(json.dumps(plan),encoding="utf-8")
    log_path.write_text(json.dumps(sessions),encoding="utf-8")
    evidence=tool["run"](roster_path,plan_path,log_path,frames_dir,sources)
    assert evidence["checkedHeaders"]==evidence["checkedCompleteStreams"]==288
    assert len(evidence["sourceRecords"])==5 and evidence["maxHeaderStartErrorMs"]==0
    cases={}
    def refuse(label, code, mutate):
        changed=copy.deepcopy(sessions)
        mutate(changed)
        try:
            tool["join"](roster,changed,plan,intake)
        except ValueError as exc:
            assert str(exc)==code, str(exc)
            cases[label]=code
        else:
            raise AssertionError(label)
    refuse("supplement_dropped","REVIEW_BLOCK_ORDER",lambda s:s[0]["blocks"].pop(16))
    refuse("reconnect_mislabeled","REVIEW_RECONNECT",lambda s:s[0]["blocks"][20]["frames"][0].update(connectionId="fixture-1"))
    refuse("supplement_duration_changed","FRAME_DURATION_OR_SETTINGS",lambda s:s[0]["blocks"][16]["prior"].update(exposureMs=9999))
    refuse("original_name_reused","ORIGINAL_NAME_REUSED",lambda s:s[1]["blocks"][0]["prior"].update(name=s[0]["blocks"][0]["prior"]["name"]))
    refuse("original_hash_reused","REVIEW_ORIGINAL_SCOPE",lambda s:s[1]["blocks"][0]["prior"].update(sha256=s[0]["blocks"][0]["prior"]["sha256"]))
    synthetic_item=sessions[0]["blocks"][16]["prior"]
    header=app["module"](app["READER"],app["HEADER_PIN"])["header"]
    try:
        app["crosscheck"](frames_dir,{**synthetic_item,"headerSha256":"0"*64},date(2026,3,1,19,tzinfo=zone.utc),5,header)
    except ValueError as exc:
        assert str(exc)=="HEADER_BRIDGE_HEADER_PIN"
        cases["supplement_header_altered"]=str(exc)
    else:
        raise AssertionError("altered header accepted")
    evidence["associationCount"]=len(evidence.pop("associations"))
    evidence.update({"fixtureOnly":True,"refusals":cases})
with output.open("x",encoding="utf-8",newline="\n") as f:
    print(json.dumps(evidence,indent=2,sort_keys=True,allow_nan=False),file=f)