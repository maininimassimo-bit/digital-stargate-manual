"""Re-read 32 real XISF-format fixtures linked to timing and covariance claims."""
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

import verifica as v

ROOT=Path(__file__).parent.parent
cv_fixture=runpy.run_path(str(ROOT/"BKL051-F06-proposta-dose-covarianza-20261206/collauda.py"))["fixture"]


def fixture(root):
    cov=cv_fixture("monotone")
    start=datetime(2026,1,1,tzinfo=timezone.utc)
    timing={"schema":"BKL051_F06_EQUAL_DURATION_LAG_DOSE_TIMING_INPUT_V1",
            "orderModel":"permuted","durationTicks":10,"clockTicksPerSecond":5,"sessions":[]}
    inventory={"schema":"BKL051_F06_EQUAL_DURATION_LAG_DOSE_ORIGINALS_V1","geometry":[4,3],"originals":[]}

    def write(kind):
        ordinal=len(inventory["originals"])+1
        name=f"synthetic-{ordinal:02d}.xisf"
        stamp=(start+timedelta(seconds=ordinal*3)).isoformat()
        obj=ET.Element("xisf")
        image=ET.SubElement(obj,"Image",geometry="4:3:1",imageType=kind,sampleFormat="UInt16",
                            location="attachment:1024:24")
        kw={"IMAGETYP":kind,"INSTRUME":"synthetic-QHY","GAIN":"15","OFFSET":"132","SET-TEMP":"-10.0",
            "XBINNING":"1","YBINNING":"1","EXPTIME":"2.0","DATE-OBS":stamp}
        for key,value in kw.items():
            ET.SubElement(image,"FITSKeyword",name=key,value=value)
        xml=ET.tostring(obj)
        header=b"XISF0100"+struct.pack("<II",len(xml),0)+xml
        raw=header.ljust(1024,b"\x00")+struct.pack("<12H",*[ordinal]*12)
        (root/name).write_bytes(raw)
        digest=sha256(raw).hexdigest()
        inventory["originals"].append({"name":name,"sha256":digest,"headerSha256":sha256(header).hexdigest(),
                                      "kind":kind})
        return digest

    for idx,session in enumerate(cov["sessions"]):
        if idx==1:
            session["flatPairs"]=[session["flatPairs"][i] for i in (1,0,2,3,5,4)]
        for p in session["darkPairs"]:
            p["frames"]=[write("DARK"),write("DARK")]
        clock={"id":session["id"],"timingReceiptSha256":sha256(session["id"].encode()).hexdigest(),"pairs":[]}
        for i,p in enumerate(session["flatPairs"]):
            frames=[write("FLAT"),write("FLAT")]
            p["frames"]=frames
            p["sequence"]=i+1
            clock["pairs"].append({"ordinal":i+1,"level":p["level"],"responseAvailable":True,"frames":[
                {"sha256":h,"durationTicks":10,"startTick":5000*idx+100*i+20*j}
                for j,h in enumerate(frames)]})
        timing["sessions"].append(clock)
    return cov,timing,inventory


def run(root):
    c,t,inv=fixture(root)
    ok=v.verify(c,t,inv,root)
    assert ok["originalCount"]==32
    assert sum(row["role"]=="DARK" for row in ok["originals"])==8
    assert ok["xisfStreamAndHeaderVerified"] and not ok["covariancesRecomputedFromPixels"]
    rejected={}

    def reject(expected, inventory=inv):
        try:
            v.verify(c,t,inventory,root)
        except ValueError as exc:
            assert str(exc)==expected,(expected,str(exc))
            rejected[expected]=True
        else:
            raise AssertionError(expected)

    wrong=deepcopy(inv)
    wrong["originals"][0]["kind"]="FLAT"
    reject("ORIGINAL_INVENTORY_ROLE_OR_HEADER_DIFFERS",wrong)
    wrong=deepcopy(inv)
    wrong["originals"][0]["name"]="../elsewhere.xisf"
    reject("ORIGINAL_NAME_INVALID",wrong)
    wrong=deepcopy(inv)
    wrong["originals"][0]["headerSha256"]="0"*64
    reject("ORIGINAL_HEADER_DIFFERS",wrong)
    leaf=root/inv["originals"][0]["name"]
    data=leaf.read_bytes()
    leaf.write_bytes(data[:-1]+bytes([1-data[-1]]))
    reject("ORIGINAL_STREAM_DIFFERS")
    return {"schema":"BKL051_F06_EQUAL_DURATION_LAG_DOSE_ORIGINALS_FIXTURE_V1","synthetic":True,
            "originalCount":ok["originalCount"],"darkFrames":8,"flatFrames":24,
            "readback":ok,"rejected":rejected}


if __name__=="__main__":
    with tempfile.TemporaryDirectory() as temp:
        result=run(Path(temp))
    with Path(sys.argv[1]).open("x", encoding="utf-8", newline="\n") as out:
        json.dump(result,out,indent=2,allow_nan=False)
        out.write("\n")
