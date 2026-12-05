"""Join the generated original XISF files to a calibrated trigger fixture."""
from hashlib import sha256
from pathlib import Path
import runpy
import sys

base, scratch, output = map(Path, sys.argv[1:])
verify = runpy.run_path(str(Path(__file__).with_name("verifica.py")))
readback = verify["load"](verify["TRIGGER"], verify["TRIGGER_PIN"])
bridge = readback["bridge"]()
cal_path = base / "BKL051-F06-QHY695A-qualifica-trigger-out-20261204"
cal_fixture = cal_path / "collauda.py"
cal_module = cal_path / "qualifica-trigger.py"
verify["load"](cal_module, bridge["CAL_PIN"])
code = cal_fixture.read_bytes()
assert sha256(code).hexdigest() == "3b6c76d2a8bfd115d70e8d6b74bd9ceb64716b40bc519a548335829b69ca4541"
fragment, marker, _ = code.partition(b"\nbase = checker.validate(")
assert marker
sys.argv = [str(cal_fixture), str(cal_module), str(output)]
cal = {}
exec(compile(fragment, str(cal_fixture), "exec"), cal)
directory = base / "BKL051-F06-originali-XISF-288-20261205"
fixture = directory / "collauda.py"
code = fixture.read_bytes()
assert sha256(code).hexdigest() == "d8b41ab75d8d7af40690bd09b241a056d82ad9100b30c8945368d81fe089eb3c"
text, marker, _ = code.decode().partition('    evidence=tool["run"]')
assert marker
addition = """
    policy = cal["policy"]
    trials = cal["doc"]
    policy["cameraIdentitySha256"] = trials["cameraIdentitySha256"] = plan["cameraIdentityAttestationSha256"]
    policy_bytes = bridge["packet_bytes"](policy)
    policy_pin = bridge["sha"](policy_bytes)
    trials["policySha256"] = policy_pin
    trials_bytes = bridge["packet_bytes"](trials)
    trials_pin = bridge["sha"](trials_bytes)
    calibration = cal["checker"].validate(policy_bytes, trials_bytes)
    corrections = {(row["duration"], row["connection"]): row["correctionTicks"] for row in calibration["groups"]}
    packet = dict(schema="BKL051_F06_DECLARED_TRIGGER_EVIDENCE_V1", toleranceUs=1000,
                  calibrationPolicySha256=policy_pin, calibrationTrialsSha256=trials_pin, sessions=[],
                  telemetrySha256=bridge["sha"](log_path.read_bytes()))
    packet.update({key: policy[key] for key in bridge["BINDINGS"]})
    exports=[]
    for observer in sessions:
        label=observer["session"]
        entries=[r for r in roster if r["session"]==str(label)]
        measured=[item for block in observer["blocks"] for item in [block["prior"],*block["frames"]]]
        intervals=[]
        for slot, frame in zip(entries, measured, strict=True):
            start,end=(frame[key]*1000+1000000 for key in ("startMs","endMs"))
            canonical=slot["blockSequence"]
            branch=bridge["route"](slot)[0]
            offsets=corrections[slot["durationLabel"],branch]
            start_shift=sum(offsets["start"])//2
            end_shift=sum(offsets["end"])//2
            intervals.append({"reviewOrder":int(slot["reviewOrder"]),"slotOrigin":slot["slotOrigin"],
                              "canonicalBlockSequence":int(canonical) if canonical else None,
                              "blockId":slot["blockId"],"frame":int(slot["frame"]),
                              "connectionId":frame["connectionId"],
                              "originalName":frame["name"],"originalSha256":frame["sha256"],
                              "hostCommandQpc":start-100,"hostReturnQpc":start+100,
                              "hostReadyQpc":end+100,"startTriggerBracket":[start-start_shift-5,start-start_shift+5],
                              "endTriggerBracket":[end-end_shift-5,end-end_shift+5]})
        last=intervals[-1]["hostReadyQpc"]+1000000
        record={"session":label,"hostClock":"windows_qpc","edgeSource":"qhy695a_trigger_out",
                "hostFrequencyHz":1000000,"monitorFrequencyHz":1000000,"rateErrorPpm":0,
                "sessionOriginHostQpc":1000000,"monitorCounterId":policy["captureCounterId"],
                "observedPolarity":policy["polarity"],"clockAlignmentAttestationSha256":observer["clockAlignmentAttestationSha256"],
                "anchors":[{"monitorTick":n,"hostQpcBracket":[n,n]} for n in (0,last)],"frames":intervals}
        export={"schema":readback["SCHEMA"],"configurationSha256":policy["monitorConfigurationSha256"],
                "metadata":{key:record[key] for key in readback["METADATA"]},
                "events":[{key: frame[key] for key in readback["EVENT"]} for frame in intervals]}
        export_bytes=bridge["packet_bytes"](export)
        record["monitorOriginalSha256"]=bridge["sha"](export_bytes)
        packet["sessions"].append(record)
        exports.append(export_bytes)
    raw_parameters=(bridge["packet_bytes"](packet),policy_bytes,trials_bytes,*exports)
    data_paths=[root/name for name in ("trigger.json","policy.json","trials.json","capture1.json","capture2.json")]
    for path, data in zip(data_paths, raw_parameters, strict=True):
        path.write_bytes(data)
    def check():
        return verify["run"](roster_path,plan_path,log_path,*data_paths,frames_dir,sources,
                             config_pin=policy["monitorConfigurationSha256"],policy_pin=policy_pin,
                             trials_pin=trials_pin,tolerance_us=1000,rate_error_ppm=0)
    report=check()
    assert report["checkedXisfStreams"]==report["checkedRawTriggerEvents"]==288
    native=tool["run"](roster_path,plan_path,log_path,frames_dir,sources)["associations"]
    assert report["associationsSha256"]==verify["join"](packet,native)
    target=frames_dir/pattern_target
    with target.open("r+b") as stream:
        stream.seek(-1,2)
        last=stream.read(1)
        stream.seek(-1,2)
        stream.write(bytes([last[0]^1]))
    try:
        check()
    except ValueError as exc:
        report["corruptedXisfRefusal"]=str(exc)
        assert any(token in str(exc) for token in ("SHA256","HASH","DIGEST","PIN")),str(exc)
    else:
        raise AssertionError("Corrupted XISF accepted")
    native[96]["originalLeaf"]=native[97]["originalLeaf"]
    try:
        verify["join"](packet,native)
    except ValueError as exc:
        assert str(exc)=="F06_TRIGGER_ORIGINAL_ASSOCIATION"
        report["differentAssociationRefusal"]=str(exc)
    else:
        raise AssertionError("Different association accepted")
    report["syntheticFixture"]=True
with output.open("x",encoding="utf-8",newline="\\n") as out:
    print(json.dumps(report,indent=2,sort_keys=True,allow_nan=False),file=out)
"""
legacy = base / "BKL051-F06-telemetria-header-XISF-20261204/collauda.py"
roster = base / "BKL051-F06-quartetto-con-riconnessione-preservata-20261205/candidata.csv"
sys.argv = [str(fixture), str(directory / "verifica.py"), str(legacy), str(roster), str(scratch), str(output)]
exec(compile(text+addition, str(fixture), "exec"),
     {"cal":cal,"verify":verify,"readback":readback,"bridge":bridge,"pattern_target":"original-1-097.xisf"})
