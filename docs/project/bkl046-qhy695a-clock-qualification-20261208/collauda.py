"""Exercise the clock guard with the frozen dose-reader FITS regression."""
from copy import deepcopy
from datetime import datetime, timedelta, timezone
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys
from tempfile import TemporaryDirectory


def main(runtime, old, output):
    sys.path.insert(0,str(runtime))
    root=Path(__file__).parent
    verify=runpy.run_path(str(root/"verifica.py"))
    reader_path=old/"estrai.py"
    _,protocol=verify["load_reader"](reader_path,root)
    fixture=old/"collauda.py"
    data=verify["read"](fixture,protocol["fixtureSha256"]).decode()
    checked={}

    def run_clock_checks(acq):
        spec_bytes=(acq/"manifest.json").read_bytes()
        spec=json.loads(spec_bytes)
        start=datetime(2026,12,8,tzinfo=timezone.utc)
        case=dict(schema="BKL046_CAMERA_CLOCK_EVIDENCE_V1",
                  configurationSha256=spec["configuration"]["sha256"],
                  monitorLogSha256=spec["monitor"]["sha256"],
                  inputManifestSha256=sha256(spec_bytes).hexdigest(),
                  cameraClockId="synthetic-camera",monitorClockId="synthetic-monitor",
                  independentTraceSha256=sha256(b"synthetic-events").hexdigest(),
                  driftSpecificationSha256=sha256(b"synthetic-spec").hexdigest(),
                  bounds=dict(maxRelativeDriftPpm=5,maxMarkerSpacingSeconds=200,
                              maxCombinedWindowErrorSeconds=.04),sessions=[])
        for i in range(3):
            markers=[]
            for n,offset in enumerate((-2,158,318,478,638,798)):
                t=start+timedelta(days=i,seconds=i*640+offset)
                markers.append(dict(commonEvent=f"fixture-{i}-{n}",cameraUtc=t.isoformat(),
                                    monitorUtc=(t+timedelta(milliseconds=1)).isoformat(),
                                    combinedCaptureUncertaintySeconds=.002))
            case["sessions"].append(dict(session=f"synthetic-{i}",markers=markers,
                                         continuityEvidence="NO_STEP_OR_RESET_RECORDED",
                                         continuityTraceSha256=sha256(f"fixture-continuity-{i}".encode()).hexdigest()))
        path=acq/"synchronization.json"

        def run(value):
            path.write_text(json.dumps(value),encoding="utf-8")
            return verify["validate"](reader_path,path,acq,root)

        result, extraction=run(case)
        assert sum(row["flatWindows"] for row in result["sessions"].values())==96
        assert all(row["maximumCombinedErrorSeconds"]<.004 for row in result["sessions"].values())
        assert len(extraction["rows"])==48

        def fails(value,expected):
            try:
                run(value)
            except ValueError as exc:
                assert str(exc)==expected,(str(exc),expected)
            else:
                raise AssertionError(f"unexpected acceptance: {expected}")
            return expected

        rejections=[]
        mutated=deepcopy(case)
        mutated["monitorLogSha256"]="0"*64
        rejections.append(fails(mutated,"CLOCK_INPUT_BINDING"))
        mutated=deepcopy(case)
        mutated["sessions"][0]["continuityEvidence"]="RESET"
        rejections.append(fails(mutated,"CLOCK_CONTINUITY_RECORD"))
        mutated=deepcopy(case)
        mutated["sessions"][0]["markers"][1]["commonEvent"]=mutated["sessions"][0]["markers"][0]["commonEvent"]
        rejections.append(fails(mutated,"CLOCK_MARKER_ID"))
        mutated=deepcopy(case)
        mutated["sessions"][0]["markers"].pop(0)
        rejections.append(fails(mutated,"CLOCK_UNBRACKETED_EDGE"))
        mutated=deepcopy(case)
        mutated["sessions"][0]["markers"].pop(1)
        rejections.append(fails(mutated,"CLOCK_MARKER_SPACING_OR_ORDER"))
        mutated=deepcopy(case)
        marker=mutated["sessions"][0]["markers"][2]
        marker["monitorUtc"]=(datetime.fromisoformat(marker["monitorUtc"])+timedelta(milliseconds=40)).isoformat()
        rejections.append(fails(mutated,"CLOCK_DRIFT_OR_STEP"))
        mutated=deepcopy(case)
        for marker in mutated["sessions"][0]["markers"]:
            marker["monitorUtc"]=(datetime.fromisoformat(marker["monitorUtc"])+timedelta(milliseconds=50)).isoformat()
        rejections.append(fails(mutated,"CLOCK_WINDOW_BOUND"))
        checked.update(positive=result, negative=rejections)

    checksum="                        hdu.writeto(file, checksum=True)"
    assert data.count(checksum)==1
    stable='                        hdu.add_checksum(when="2026-12-08T00:00:00")\n'
    data=data.replace(checksum,stable+"                        hdu.writeto(file)")
    anchor='    extracted = reader.extract(root)'
    assert data.count(anchor)==1
    scope=dict(__file__=str(fixture),__name__="regression_source",check_clock=run_clock_checks)
    exec(compile(data.replace(anchor,"    check_clock(root)\n"+anchor),str(fixture),"exec"),scope)
    analyzer=scope["analyzer"]
    plan,pin=analyzer.load(scope["PLAN"]/"protocollo.json")
    assert pin==analyzer.PLAN_SHA256
    with TemporaryDirectory(prefix="BKL046-clock-test-") as directory:
        raw_result=scope["synthetic"](Path(directory),plan)
    report=dict(schema="BKL046_CAMERA_CLOCK_CHECK_VALIDATION_V1",cameraFixture=raw_result,
                clockFixture=checked,physicalCapturePerformed=False,productionQualified=False)
    with output.open("x",encoding="utf-8",newline="\n") as writer:
        json.dump(report,writer,sort_keys=True,allow_nan=False,indent=2)
        writer.write("\n")


if __name__=="__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))