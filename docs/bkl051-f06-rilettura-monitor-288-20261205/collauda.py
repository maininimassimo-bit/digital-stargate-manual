from hashlib import sha256
from pathlib import Path
import runpy
import sys

module_path, fixture_path, *arguments = map(Path,sys.argv[1:])
source_tool=runpy.run_path(str(module_path))
source=fixture_path.read_bytes()
assert sha256(source).hexdigest()=="eb12d7ee5e13db060989e25dbac85f9bdfa993c6ebe36c019a26251435bd7b65"
text=source.decode()
anchor="    good=check()"
replacement="""    config=chain["digest"](b"fixture monitor configuration")
    exports=[]
    for declared in physical["sessions"]:
        capture={key:declared[key] for key in ("session","edgeSource","monitorFrequencyHz",
                                             "clockAlignmentAttestationSha256","anchors")}
        capture.update(schema=source_tool["SCHEMA"],monitorConfigurationSha256=config,
                       frames=[{key:item[key] for key in source_tool["FIELDS"]} for item in declared["frames"]])
        raw=json.dumps(capture,sort_keys=True).encode()
        exports.append(raw)
        (sources/f"session-{declared['session']}-monitor.original").write_bytes(raw)
        declared["monitorOriginalSha256"]=chain["digest"](raw)
    evidence_path.write_text(json.dumps(physical),encoding="utf-8")
    joined=source_tool["run"](roster_path,plan_path,log_path,evidence_path,frames_dir,sources,
                          configuration_pin=config,tolerance_us=100,rate_error_ppm=0)
    good=joined["chain"]
    def reject_claim(field,expected,mutate):
        changed=copy.deepcopy(physical)
        copy_exports=list(exports)
        export=json.loads(copy_exports[0])
        mutate(export)
        copy_exports[0]=json.dumps(export,sort_keys=True).encode()
        changed["sessions"][0]["monitorOriginalSha256"]=chain["digest"](copy_exports[0])
        try:
            source_tool["reconcile"](changed,copy_exports,parse=core["read_document"],configuration_pin=config)
        except ValueError as exc:
            assert str(exc)==expected,str(exc)
            good.setdefault("sourceRefusals",{})[field]=expected
        else:
            raise AssertionError(field)
    reject_claim("different_edge","F06_MONITOR_EVENT_MISMATCH",
                 lambda x:x["frames"][96]["startMonitorBracket"].__setitem__(0,42))
    reject_claim("missing_event","F06_MONITOR_EVENT_COUNT",lambda x:x["frames"].pop(96))
    reject_claim("different_anchor","F06_MONITOR_ANCHOR_MISMATCH",
                 lambda x:x["anchors"][0].update(hostQpcBracket=[0,5]))
    reject_claim("different_configuration","F06_MONITOR_CONFIGURATION_PIN",
                 lambda x:x.update(monitorConfigurationSha256="0"*64))
    good["sourceSessions"]=joined["sourceSessions"]"""
assert text.count(anchor)==1
text=text.replace(anchor,replacement).replace('{"chain":chain}', '{"chain":chain,"source_tool":source_tool}')
sys.argv=[str(value) for value in (fixture_path,*arguments)]
exec(compile(text,str(fixture_path),"exec"),{"source_tool":source_tool})