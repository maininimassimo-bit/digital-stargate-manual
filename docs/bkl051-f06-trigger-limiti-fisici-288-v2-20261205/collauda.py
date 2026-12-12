"""Run a calibrated 288-frame limit check and two boundary controls."""
from hashlib import sha256
from pathlib import Path
import runpy
import sys

base, scratch, output = map(Path, sys.argv[1:])
limits = runpy.run_path(str(Path(__file__).with_name("verifica.py")))
previous = base / "BKL051-F06-trigger-originali-288-20261205/collauda.py"
raw = previous.read_bytes()
assert sha256(raw).hexdigest() == "d352309e4cdb6c4dc709b2f40f21532feba95ea53575d506c5b960b00e3df5ea"
text = raw.decode("utf-8")
text = text.replace('Path(__file__).with_name("verifica.py")', 'previous.with_name("verifica.py")')
start = text.index("    report=check()")
stop = text.index('    report["syntheticFixture"]=True', start)
exercise = """
    mismatched=copy.deepcopy(trials)
    for index,row in enumerate(trials["trials"]):
        start = sum(row["trigger"]["start"])//2
        end = sum(row["trigger"]["end"])//2
        placement = 5000 + index*5000000 - start
        correction = plan["durationsMs"][row["duration"]]*1000 - (end-start)
        for channel in ("trigger","optical"):
            row[channel]["start"] = [t+placement for t in row[channel]["start"]]
            row[channel]["end"] = [t+placement+correction for t in row[channel]["end"]]
    trials_bytes=bridge["packet_bytes"](trials)
    trials_pin=bridge["sha"](trials_bytes)
    packet["calibrationTrialsSha256"]=trials_pin
    raw_parameters=(bridge["packet_bytes"](packet),policy_bytes,trials_bytes,*exports)
    data_paths[0].write_bytes(raw_parameters[0])
    data_paths[2].write_bytes(trials_bytes)
    options=dict(config_pin=policy["monitorConfigurationSha256"],policy_pin=policy_pin,
                 trials_pin=trials_pin,tolerance_us=1000,rate_error_ppm=0)
    report=limits["run"](roster_path,plan_path,log_path,*data_paths,frames_dir,sources,**options)
    assert report["checkedPhysicalDurations"]==288 and report["checkedPhysicalPauses"]==48
    assert 0<report["maxPauseIntervalWidthMs"]<1
    validations={}
    def refuse(label, replacement_plan, code):
        try:
            limits["validate_limits"](verify, readback,
                (roster_path.read_bytes(),log_path.read_bytes(),*raw_parameters[:3]),
                report["evidence"],replacement_plan,options)
        except ValueError as exc:
            assert str(exc)==code,str(exc)
            validations[label]=code
        else:
            raise AssertionError(label)
    first, second = sessions[0]["blocks"][0]["prior"], sessions[0]["blocks"][0]["frames"][0]
    label = roster[1]["gapLabel"] or "connection"
    pause_centre = second["startMs"] - first["endMs"]
    gap_plan=copy.deepcopy(plan)
    assert gap_plan["gapsMs"][label][0]<pause_centre<gap_plan["gapsMs"][label][1]
    gap_plan["gapsMs"][label][0]=pause_centre
    refuse("nominal_pause_on_boundary",gap_plan,"F06_CHAIN_PHYSICAL_PAUSE")
    tight=copy.deepcopy(plan)
    tight["settings"]["exposureToleranceMs"]=0
    refuse("nominal_duration_exact_with_nonzero_uncertainty",tight,"F06_CHAIN_PHYSICAL_DURATION")
    assert report["checkedCalibrationOpticalDurations"]==24
    try:
        limits["check_calibration_durations"](mismatched,plan)
    except ValueError as exc:
        assert str(exc)=="F06_TRIGGER_LIMIT_CALIBRATION_DURATION"
        validations["calibration_label_at_wrong_duration"]=str(exc)
    else:
        raise AssertionError("Mismatched calibration durations accepted")
    report["limitRefusals"]=validations
"""
anchor='{"cal":cal,"verify":verify,"readback":readback,"bridge":bridge,"pattern_target":"original-1-097.xisf"}'
assert text.count(anchor)==1
text=(text[:start]+exercise+text[stop:]).replace(anchor,
   '{"cal":cal,"verify":verify,"readback":readback,"bridge":bridge,"limits":limits}')
exec(compile(text,str(previous),"exec"),{"__file__":str(previous),"limits":limits,"previous":previous})
