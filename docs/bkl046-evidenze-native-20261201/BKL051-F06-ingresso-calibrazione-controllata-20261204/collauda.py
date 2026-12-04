from contextlib import contextmanager
from copy import deepcopy
from datetime import datetime, timedelta, timezone
from hashlib import sha256
import json
from pathlib import Path
import runpy
import struct
import sys
import tempfile
from xml.etree import ElementTree as ET


HERE = Path(__file__).resolve().parent
VALIDATE = runpy.run_path(str(HERE/"ingresso.py"))["validate"]
READER = HERE.parent/"archive-suitability-20261023-r1"/"header_reader.py"
PIN = "7c56fc19fe8838ebeab284171cbb9d95c2e95fb78a9bfe3b106f55e79c040869"
SETTINGS = {"INSTRUME":"695A-M","XBINNING":"1","YBINNING":"1","GAIN":"15","OFFSET":"132","SET-TEMP":"-10.0"}


@contextmanager
def reject(reason):
    try:
        yield
    except ValueError as exc:
        assert str(exc) == reason, str(exc)
    else:
        raise AssertionError(reason)


def create(root, session, level, kind, slot):
    instant = datetime(2026, 12, 4, 8 + session, tzinfo=timezone.utc) + \
        timedelta(minutes=level, seconds=slot + (0 if kind == "FLAT" else 10))
    meta = dict(SETTINGS, IMAGETYP=kind, EXPTIME=str(level), FILTER="Green", **{"DATE-OBS":instant.isoformat()})
    return header(root, f"{session}-{level}-{kind}-{slot}.xisf", meta)


def header(root, name, keywords):
    document = ET.Element("xisf")
    image = ET.SubElement(document, "Image", geometry="2752:2160:1", sampleFormat="UInt16",
                          imageType=keywords["IMAGETYP"], location="attachment:4096:11888640")
    for key, value in keywords.items():
        ET.SubElement(image, "FITSKeyword", name=key, value=value)
    body = ET.tostring(document)
    raw = b"XISF0100" + struct.pack("<II",len(body),0) + body
    (root/name).write_bytes(raw)
    return dict(relative=name,headerSha256=sha256(raw).hexdigest())


def main():
    report=Path(sys.argv[1])
    module={"__file__":str(READER)}
    raw=READER.read_bytes()
    assert sha256(raw).hexdigest()==PIN
    exec(compile(raw,str(READER),"exec"),module)
    plan=dict(exposureSeconds=["1","2","3"], pairMaxSeparationSeconds=20, filter="Green",
              cameraIdentityAttestationSha256="a"*64)
    with tempfile.TemporaryDirectory(prefix="f06-calibration-intake-",dir="O:/") as scratch:
        root=Path(scratch)
        sessions=[]
        for index in range(2):
            levels=[]
            for level in (1,2,3):
                levels.append(dict(seconds=str(level), flatPairs=[[create(root,index,level,"FLAT",j) for j in (0,1)]],
                                   darkPairs=[[create(root,index,level,"DARK",j) for j in (0,1)]]))
            sessions.append(dict(levels=levels,cameraIdentityAttestationSha256="a"*64,
                                 illuminationLogSha256=str(index+1)*64))

        def run(rows=sessions, config=plan):
            return VALIDATE(root=root,sessions=rows,plan=config,reader=module["header"])

        outcome=run()
        assert outcome["headersVerified"]==24 and not outcome["scientificQualified"]
        with reject("F06_INDEPENDENT_SESSIONS"):
            run(sessions[:1])
        with reject("F06_FILTER"):
            run(config=dict(plan,filter="Red"))
        with reject("F06_FLAT_DARK_TIME"):
            run(config=dict(plan,pairMaxSeparationSeconds=3))
        variants=deepcopy(sessions)
        variants[0]["levels"][0]["darkPairs"]=[]
        with reject("F06_PAIRS_MISSING"):
            run(variants)
        variants=deepcopy(sessions)
        variants[0]["levels"][0]["flatPairs"][0][1]=variants[0]["levels"][0]["flatPairs"][0][0]
        with reject("F06_DUPLICATE_OR_ALIAS"):
            run(variants)
        variants=deepcopy(sessions)
        variants[1]["illuminationLogSha256"]=variants[0]["illuminationLogSha256"]
        with reject("F06_LIGHT_LOG"):
            run(variants)
        variants=deepcopy(sessions)
        variants[0]["levels"][0]["flatPairs"][0][0]["headerSha256"]="c"*64
        with reject("F06_HEADER_PIN"):
            run(variants)
    data=dict(inputScope="synthetic XISF headers", positive=outcome, refusals=7)
    with report.open("x",encoding="utf-8") as output:
        json.dump(data,output,indent=2)
        output.write("\n")
    print(json.dumps(data))


if __name__=="__main__":
    main()
