"""Check clock evidence before using exposure dose in physical response analysis."""
from bisect import bisect_right
from collections import defaultdict
from datetime import timedelta
from hashlib import sha256
import json
from pathlib import Path
import re
import sys


def require(condition, label):
    if not condition:
        raise ValueError(label)


def digest(raw):
    return sha256(raw).hexdigest()


def read(path, expected):
    raw=path.read_bytes()
    require(digest(raw)==expected,"SOURCE_PIN")
    return raw


def hex_pin(value):
    return isinstance(value,str) and re.fullmatch(r"[a-f0-9]{64}",value) is not None


def load_reader(reader_path, root):
    protocol_raw=read(root/"protocollo.json","44f539ea5eec161c54d80f899940c6185393a97ccd44d7fd3588c37eb8c22cfd")
    protocol=json.loads(protocol_raw)
    reader=dict(__name__="pinned_dose_reader")
    exec(compile(read(reader_path,protocol["extractorSha256"]),str(reader_path),"exec"),reader)
    return reader,protocol


def validate(reader_path, evidence_path, acquisition, root):
    reader,_=load_reader(reader_path,root)
    acquisition=acquisition.resolve(strict=True)
    spec_raw=(acquisition/"manifest.json").read_bytes()
    spec=json.loads(spec_raw.decode("utf-8-sig"))
    config=json.loads(reader["read"](acquisition,spec["configuration"]["file"],spec["configuration"]["sha256"]))
    evidence_raw=evidence_path.read_bytes()
    evidence=json.loads(evidence_raw)
    require(evidence["schema"]=="BKL046_CAMERA_CLOCK_EVIDENCE_V1","CLOCK_SCHEMA")
    require(evidence["configurationSha256"]==spec["configuration"]["sha256"]
            and evidence["monitorLogSha256"]==spec["monitor"]["sha256"]
            and evidence["inputManifestSha256"]==digest(spec_raw),"CLOCK_INPUT_BINDING")
    settings=evidence["bounds"]
    drift=settings["maxRelativeDriftPpm"]
    spacing=settings["maxMarkerSpacingSeconds"]
    tolerance=settings["maxCombinedWindowErrorSeconds"]
    finite=reader["number"]
    require(all(finite(value) and value>0 for value in (drift,spacing,tolerance))
            and tolerance==config["monitorWindowToleranceSeconds"],"CLOCK_LIMITS")
    require(evidence["cameraClockId"] and evidence["monitorClockId"]
            and evidence["cameraClockId"]!=evidence["monitorClockId"],"CLOCK_CHANNELS")
    require(hex_pin(evidence["driftSpecificationSha256"]) and hex_pin(evidence["independentTraceSha256"]),
            "CLOCK_PROVENANCE_REFERENCES")

    markers={}
    marker_ids=set()
    parse=reader["timepoint"]
    for session in evidence["sessions"]:
        key=session["session"]
        require(key not in markers and session["continuityEvidence"]=="NO_STEP_OR_RESET_RECORDED",
                "CLOCK_CONTINUITY_RECORD")
        require(hex_pin(session["continuityTraceSha256"]),"CLOCK_CONTINUITY_PIN")
        series=[]
        for row in session["markers"]:
            ident=row["commonEvent"]
            require(isinstance(ident,str) and ident and ident not in marker_ids,"CLOCK_MARKER_ID")
            marker_ids.add(ident)
            camera,monitor=parse(row["cameraUtc"]),parse(row["monitorUtc"])
            uncertainty=row["combinedCaptureUncertaintySeconds"]
            require(finite(uncertainty) and uncertainty>0,"CLOCK_UNCERTAINTY")
            series.append((camera,monitor,(monitor-camera).total_seconds(),uncertainty))
        require(len(series)>=3,"CLOCK_TOO_FEW_MARKERS")
        for a,b in zip(series,series[1:]):
            dt=(b[0]-a[0]).total_seconds()
            require(0 < dt <= spacing and a[1]<b[1],"CLOCK_MARKER_SPACING_OR_ORDER")
            require(abs(b[2]-a[2])<=a[3]+b[3]+dt*drift/1e6,"CLOCK_DRIFT_OR_STEP")
        markers[key]=series

    planned={item["sha256"]:row["session"] for row in spec["pairs"] for item in row["flat"]}
    require(len(planned)==2*len(spec["pairs"]) and set(planned.values())==set(markers),"CLOCK_SESSION_SCOPE")
    logger=json.loads(reader["read"](acquisition,spec["monitor"]["file"],spec["monitor"]["sha256"]))
    dose_rows={row["flatSha256"]:row for row in logger["rows"]}
    require(len(dose_rows)==len(logger["rows"]) and set(planned)==set(dose_rows),"CLOCK_DOSE_ROSTER")

    bounds=defaultdict(list)
    decode=reader["decode_frame"]

    def edge_bound(series, edge):
        i=bisect_right(series,edge,key=lambda point:point[0])
        require(0<i<len(series) and series[0][0]<edge<series[-1][0],"CLOCK_UNBRACKETED_EDGE")
        return min(abs(point[2])+point[3]+abs((point[0]-edge).total_seconds())*drift/1e6
                   for point in (series[i-1],series[i]))

    def decode_with_clock(raw,fields,role):
        image,start,exposure=decode(raw,fields,role)
        if role=="flat":
            pin=digest(raw)
            session=planned[pin]
            entry=dose_rows[pin]
            stop=start+timedelta(seconds=exposure)
            measured=(parse(entry["startUtc"]),parse(entry["endUtc"]))
            errors=[]
            for edge,recorded in zip((start,stop),measured,strict=True):
                bound=edge_bound(markers[session],edge)
                window=abs((edge-recorded).total_seconds())
                total=bound+window
                require(total<=tolerance,"CLOCK_WINDOW_BOUND")
                errors.append(total)
            bounds[session].append(max(errors))
        return image,start,exposure

    reader["decode_frame"]=decode_with_clock
    extracted=reader["extract"](acquisition)
    require(sum(map(len,bounds.values()))==len(planned),"CLOCK_INCOMPLETE_EDGE_REPLAY")
    result=dict(schema="BKL046_CAMERA_CLOCK_CHECK_RESULT_V1", evidenceSha256=digest(evidence_raw),
              manifestSha256=digest(spec_raw), clockBoundsSeconds=tolerance,
              sessions={key:dict(anchors=len(markers[key]), flatWindows=len(values),
                                 maximumCombinedErrorSeconds=max(values))
                        for key,values in sorted(bounds.items())},
              conditionalClockCheckPassed=True, externalClockTraceAuthenticated=False,
              physicalQhy695aValidated=False, nativeExecutions=0, scientificClosures=0)
    return result,extracted


def main(runtime, reader, evidence, acquisition, output):
    sys.path.insert(0,str(runtime))
    report,_=validate(reader,evidence,acquisition,Path(__file__).parent)
    with output.open("x",encoding="utf-8",newline="\n") as writer:
        json.dump(report,writer,sort_keys=True,allow_nan=False,indent=2)
        writer.write("\n")


if __name__=="__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))