"""Check one integrated chain and two adverse cases using sparse XISF fixtures."""
import hashlib
from pathlib import Path
import runpy
import sys

module_path, xisf_fixture, legacy_fixture, roster, scratch, output = map(Path,sys.argv[1:])
chain=runpy.run_path(str(module_path))
source=xisf_fixture.read_bytes()
assert hashlib.sha256(source).hexdigest()=="d8b41ab75d8d7af40690bd09b241a056d82ad9100b30c8945368d81fe089eb3c"
text=source.decode().split('    evidence=tool["run"]',1)[0]
addition='''
    evidence_path=root/"physical.json"
    scopes=(chain["load"](*item) for item in chain["FILES"])
    next(scopes)
    edge=next(scopes)
    core=edge["read_clock"](chain["CLOCK"])
    witnesses=[]
    for observer in sessions:
        label=observer["session"]
        entries=[r for r in roster if r["session"]==str(label)]
        measured=[item for block in observer["blocks"] for item in [block["prior"],*block["frames"]]]
        intervals=[]
        for slot,frame in zip(entries,measured,strict=True):
            start,end=(frame[key]*1000+1000000 for key in ("startMs","endMs"))
            canonical=slot["blockSequence"]
            intervals.append({"reviewOrder":int(slot["reviewOrder"]),"slotOrigin":slot["slotOrigin"],
                              "canonicalBlockSequence":int(canonical) if canonical else None,
                              "blockId":slot["blockId"],"frame":int(slot["frame"]),
                              "originalName":frame["name"],"originalSha256":frame["sha256"],
                              "hostCommandQpc":start-100,"hostReturnQpc":start+100,
                              "hostReadyQpc":end+100,"startMonitorBracket":[start-10,start+10],
                              "endMonitorBracket":[end-10,end+10]})
        last=intervals[-1]["hostReadyQpc"]+1000000
        monitor=source(f"session-{label}-monitor.original",f"fixture independent monitor {label}".encode())
        witnesses.append({"session":label,"hostClock":core["HOST_CLOCK"],"edgeSource":core["EDGE_SOURCE"],
                          "hostFrequencyHz":1000000,"monitorFrequencyHz":1000000,"rateErrorPpm":0,
                          "sessionOriginHostQpc":1000000,"monitorOriginalSha256":monitor,
                          "clockAlignmentAttestationSha256":observer["clockAlignmentAttestationSha256"],
                          "anchors":[{"monitorTick":n,"hostQpcBracket":[n,n]} for n in (0,last)],
                          "frames":intervals})
    physical={"schema":edge["EVIDENCE_SCHEMA"],"rosterSha256":edge["ROSTER_PIN"],
              "telemetrySha256":chain["digest"](log_path.read_bytes()),"toleranceUs":100,
              "sessions":witnesses}
    evidence_path.write_text(json.dumps(physical),encoding="utf-8")
    def check():
        return chain["run"](roster_path,plan_path,log_path,evidence_path,frames_dir,sources,
                            tolerance_us=100,rate_error_ppm=0)
    good=check()
    assert good["checkedXisf"]==288 and good["checkedPhysicalPauses"]==48
    tested={}
    def refuse(label,code,check):
        try:
            check()
        except ValueError as exc:
            assert str(exc)==code,str(exc)
            tested[label]=code
        else:
            raise AssertionError(label)
    shifted=copy.deepcopy(plan)
    first=roster[1]["gapLabel"]
    shifted["gapsMs"][first][0]+=100
    refuse("central_pause_on_limit","F06_CHAIN_PHYSICAL_PAUSE",
           lambda:chain["pause_check"](roster,shifted,sessions,physical,core))
    (sources/"session-1-monitor.original").write_bytes(b"changed monitor")
    refuse("monitor_bytes_altered","SOURCE_HASH",check)
    good.update(fixtureOnly=True,refusals=tested)
with output.open("x",encoding="utf-8",newline="\\n") as f:
    print(json.dumps(good,indent=2,sort_keys=True,allow_nan=False),file=f)
'''
sys.argv=[str(value) for value in (xisf_fixture,module_path.parent.parent/"BKL051-F06-originali-XISF-288-20261205/verifica.py",
                                  legacy_fixture,roster,scratch,output)]
exec(compile(text+addition,str(xisf_fixture),"exec"),{"chain":chain})