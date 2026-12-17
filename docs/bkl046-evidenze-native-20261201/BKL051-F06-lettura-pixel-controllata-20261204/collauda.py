from datetime import datetime, timedelta, timezone
from hashlib import sha256
import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
from xml.etree import ElementTree as ET


sys.path.insert(0,"O:/BKL046-ACS-WFC-runtime-7.2.0")
import numpy as np


SHAPE=(2160,2752)
DIRECTORY=Path(__file__).resolve().parent
IMAGER={"INSTRUME":"695A-M","XBINNING":"1","YBINNING":"1","GAIN":"15","OFFSET":"132","SET-TEMP":"-10.0"}


def digest(raw):
    return sha256(raw).hexdigest()


def generate(root):
    rng=np.random.default_rng(11604)
    sessions=[]
    for run in (0,1):
        levels=[]
        for duration in (1,2,3):
            values=dict(seconds=str(duration))
            for kind, field in (("FLAT","flatPairs"),("DARK","darkPairs")):
                pair=[]
                for i in (0,1):
                    instant = datetime(2026,12,4,8+run,tzinfo=timezone.utc) + \
                        timedelta(minutes=duration,seconds=i+(0 if kind=="FLAT" else 10))
                    keywords=dict(IMAGER,IMAGETYP=kind,FILTER="Green",EXPTIME=str(duration),
                                  **{"DATE-OBS":instant.isoformat()})
                    doc=ET.Element("xisf",xmlns="http://www.pixinsight.com/xisf")
                    image=ET.SubElement(doc,"Image",geometry="2752:2160:1",sampleFormat="UInt16",
                                        imageType=kind,location=f"attachment:4096:{2*np.prod(SHAPE)}")
                    for key,value in keywords.items():
                        ET.SubElement(image,"FITSKeyword",name=key,value=value)
                    body=ET.tostring(doc)
                    prefix=b"XISF0100"+struct.pack("<II",len(body),0)+body
                    rate=1800 if kind=="FLAT" else 2
                    data=rng.poisson(rate*duration,SHAPE).astype(np.float32)
                    data+=rng.normal(0,6,SHAPE).astype(np.float32)
                    pixels=np.rint(2000+1.6*data).astype("<u2")
                    name=f"{run}-{duration}-{kind}-{i}.xisf"
                    path=root/name
                    with path.open("wb") as stream:
                        stream.write(prefix)
                        stream.seek(4096)
                        stream.write(memoryview(pixels).cast("B"))
                    pair.append(dict(relative=name,headerSha256=digest(prefix),fileSha256=digest(path.read_bytes())))
                values[field]=[pair]
            levels.append(values)
        sessions.append(dict(levels=levels,cameraIdentityAttestationSha256="a"*64,
                             illuminationLogSha256=str(run+1)*64))
    return sessions


def call(root, stage, plan, sessions, name):
    plan_path=stage/"fixture-plan.json"
    sessions_path=stage/"fixture-sessions.json"
    report=stage/(name+".json")
    plan_raw=json.dumps(plan).encode()
    session_raw=json.dumps(sessions).encode()
    plan_path.write_bytes(plan_raw)
    sessions_path.write_bytes(session_raw)
    arguments = [sys.executable,"-I","-S","-B",str(DIRECTORY/"misura.py"),
                 "--root",str(root),"--plan",str(plan_path),"--plan-sha256",digest(plan_raw),
                 "--sessions",str(sessions_path),"--sessions-sha256",digest(session_raw),"--out",str(report)]
    result=subprocess.run(arguments,capture_output=True,timeout=60)
    return result,report


def main():
    report=Path(sys.argv[1])
    with tempfile.TemporaryDirectory(prefix="f06-pinned-pixel-",dir="O:/") as scratch:
        stage=Path(scratch)
        root=stage/"originals"
        root.mkdir()
        plan=dict(exposureSeconds=["1","2","3"], fitIndices=[0,1,2], pairMaxSeparationSeconds=20,
                  filter="Green",cameraIdentityAttestationSha256="a"*64)
        sessions=generate(root)
        result,valid=call(root,stage,plan,sessions,"valid")
        if result.returncode:
            raise RuntimeError(result.stderr.decode(errors="replace"))
        measurement=json.loads(valid.read_bytes())
        gains=[row["gainADUPerElectron"] for row in measurement["sessions"]]
        assert all(abs(value-1.6)<.02 for value in gains)
        assert len(measurement["originals"])==24 and not measurement["cameraScientificallyQualified"]
        row=sessions[0]["levels"][0]["flatPairs"][0][0]
        other=sessions[0]["levels"][0]["flatPairs"][0][1]
        path=root/row["relative"]
        with path.open("r+b") as file:
            file.seek(4096)
            first_byte=file.read(1)
            file.seek(4096)
            file.write(bytes([first_byte[0]^0xff]))
        result,failed=call(root,stage,plan,sessions,"corrupted")
        assert result.returncode != 0 and b"F06_INPUT_PIN" in result.stderr and not failed.exists(), result.stderr
        duplicate=(root/other["relative"]).read_bytes()[4096:]
        with path.open("r+b") as file:
            file.seek(4096)
            file.write(duplicate)
        row["fileSha256"]=digest(path.read_bytes())
        result,failed=call(root,stage,plan,sessions,"repeated")
        assert result.returncode != 0 and b"F06_REPEATED_PIXEL_PAYLOAD" in result.stderr and not failed.exists(), result.stderr
    outcome=dict(schema="BKL051_F06_PINNED_PIXEL_PIPELINE_REHEARSAL_V1", headerCount=24,
                 uniquePayloadHashes=24,gainRecoveredADUPerElectron=gains,
                 modifiedPayloadRejectedWithoutReport=True, duplicatePixelsWithDifferentHeadersRejected=True,
                 scope="synthetic XISF containers with full-size pixels", physicalCameraQualified=False,
                 nativePixInsightExecuted=False)
    with report.open("x",encoding="utf-8") as file:
        json.dump(outcome,file,indent=2,allow_nan=False)
        file.write("\n")
    print(json.dumps(outcome))


if __name__=="__main__":
    main()
