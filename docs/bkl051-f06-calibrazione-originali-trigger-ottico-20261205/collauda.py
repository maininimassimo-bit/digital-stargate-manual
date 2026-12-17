"""Exercise both calibration export readbacks with the full F06 fixture."""
from hashlib import sha256
from pathlib import Path
import runpy
import sys

base, scratch, output = map(Path, sys.argv[1:])
capture_tool = runpy.run_path(str(Path(__file__).with_name("verifica.py")))
previous_limits = base / "BKL051-F06-trigger-limiti-fisici-288-v2-20261205/collauda.py"
raw = previous_limits.read_bytes()
assert sha256(raw).hexdigest() == "a075ec47030fdb42f4c2b3742195aa8aa48f56c1bcb555aba3e2b3b9e68f253e"
text = raw.decode("utf-8").replace('Path(__file__).with_name("verifica.py")', 'previous_limits.with_name("verifica.py")')
marker = '    report=limits["run"](roster_path,plan_path,log_path,*data_paths,frames_dir,sources,**options)'
extra = """
    optical_pin = bridge["sha"](b"fixture independent optical channel configuration")
    raw_exports = []
    for channel, config_pin, counter_key, source_role in (
            ("trigger", options["config_pin"], "captureCounterId", "qhy695a_trigger_out"),
            ("optical", optical_pin, "opticalCounterId", "independent_optical_integration_probe")):
        export = {"schema": capture_tool["SCHEMA"], "source": source_role, "configurationSha256": config_pin,
                   "counterId": trials[counter_key], "counterHz": trials["counterHz"],
                   "trials": [{**{k: row[k] for k in capture_tool["FIELDS"]}, "brackets": row[channel]}
                              for row in trials["trials"]]}
        raw_exports.append(bridge["packet_bytes"](export))
    trials["captureSourceSha256"], trials["opticalSourceSha256"] = map(bridge["sha"],raw_exports)
    trials_bytes = bridge["packet_bytes"](trials)
    options["trials_pin"] = bridge["sha"](trials_bytes)
    packet["calibrationTrialsSha256"] = options["trials_pin"]
    raw_parameters = (bridge["packet_bytes"](packet), policy_bytes, trials_bytes, *exports)
    data_paths[0].write_bytes(raw_parameters[0])
    data_paths[2].write_bytes(trials_bytes)
    original_paths = (root/"calibration-trigger.json", root/"calibration-optical.json")
    for path, data in zip(original_paths, raw_exports, strict=True):
        path.write_bytes(data)
    outcome = capture_tool["run"](roster_path,plan_path,log_path,*data_paths,frames_dir,sources,
                                  *original_paths,optical_config_pin=optical_pin,**options)
    report = outcome["result"]
    assert [row["trials"] for row in outcome["calibrationSources"]]==[24,24]
    failures={}
    def reject(label, expected, channel, mutate, rehash):
        observed=copy.deepcopy(trials)
        exports=list(raw_exports)
        changed=json.loads(exports[channel])
        mutate(changed)
        exports[channel]=bridge["packet_bytes"](changed)
        if rehash:
            observed[("captureSourceSha256","opticalSourceSha256")[channel]]=bridge["sha"](exports[channel])
        try:
            capture_tool["reconcile"](observed,*exports,trigger_config_pin=options["config_pin"],
                                      optical_config_pin=optical_pin)
        except ValueError as exc:
            assert str(exc)==expected,str(exc)
            failures[label]=expected
        else:
            raise AssertionError(label)
    reject("raw_edited", "F06_CAL_EXPORT_BYTES", 0,
           lambda x:x["trials"][1]["brackets"]["end"].__setitem__(0,42), False)
    reject("optical_edge_rehashed","F06_CAL_EXPORT_TRIAL_MISMATCH",1,
           lambda x:x["trials"][3]["brackets"]["start"].__setitem__(0,42), True)
    reject("optical_split_rehashed","F06_CAL_EXPORT_TRIAL_MISMATCH",1,
           lambda x:x["trials"][3].update(split="calibration"), True)
    reject("capture_missing_trial_rehashed","F06_CAL_EXPORT_COUNT",0,
           lambda x:x["trials"].pop(0), True)
    reject("optical_configuration_rehashed","F06_CAL_EXPORT_HEADER",1,
           lambda x:x.update(configurationSha256="0"*64), True)
    reject("changed_clock_counter_rehashed","F06_CAL_EXPORT_HEADER",0,
           lambda x:x.update(counterId="fixture-other-counter"), True)
    report["calibrationSources"] = outcome["calibrationSources"]
    report["calibrationExportRefusals"] = failures
    report["externalProvenanceAuthenticated"] = outcome["externalProvenanceAuthenticated"]
"""
assert text.count(marker) == 1
text = text.replace(marker, extra)
text = text.replace('"bridge":bridge,"limits":limits}\')', '"bridge":bridge,"limits":limits,"capture_tool":capture_tool}\')')
anchor='{"__file__":str(previous),"limits":limits,"previous":previous}'
assert text.count(anchor)==1
text=text.replace(anchor,'{"__file__":str(previous),"limits":limits,"previous":previous,"capture_tool":capture_tool}')
exec(compile(text,str(previous_limits),"exec"),
     {"capture_tool":capture_tool,"previous_limits":previous_limits})
