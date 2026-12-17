import ctypes as ct
from ctypes import wintypes as w
from datetime import datetime,timezone,timedelta
from hashlib import sha256,file_digest
import json
import msvcrt
from pathlib import Path
import runpy
import struct
import sys
import tempfile
from xml.etree import ElementTree as ET

here=Path(__file__).parent
app=runpy.run_path(str(here/"incrocia.py"))
intake=app["module"](app["INTAKE"],app["INTAKE_PIN"])
reader=app["module"](app["READER"],app["HEADER_PIN"])["header"]
designfile=here.parent/"BKL051-F06-confondimento-ordine-pausa-20261204/riscontro.json"
design=json.loads(designfile.read_bytes())["prospectiveDesign"]
settings=dict(model="695A-M",gain=15,offset=132,binning=1,setpointC=-10,exposureToleranceMs=5)
plan=dict(durationsMs={"D1":1000,"D2":3000},gapsMs={"short":[3000,3500],"long":[19000,20000],
                                                   "connection":[15000,16000]},
          settings=settings,headerTimeToleranceMs=5,
          cameraIdentityAttestationSha256=sha256(b"fixture camera").hexdigest())

kernel=ct.WinDLL("kernel32",use_last_error=True)
kernel.DeviceIoControl.argtypes=[w.HANDLE,w.DWORD,ct.c_void_p,w.DWORD,ct.c_void_p,w.DWORD,ct.POINTER(w.DWORD),ct.c_void_p]
kernel.DeviceIoControl.restype=w.BOOL
parent=Path("C:/Users/DSGSetup/AppData/Local").resolve(strict=True)
root=Path(tempfile.mkdtemp(prefix="DSG-F06-XISF-bridge-",dir=parent))
assert root.resolve().parent==parent
frames_dir=root/"originals"
frames_dir.mkdir()

def fixture(name,time,duration,connection,clock,*,change=None,truncate=False):
    nominal=plan["durationsMs"][duration]
    utc=clock+timedelta(milliseconds=time)
    keywords=dict(app["EXACT"], **{"SET-TEMP":"-10.0","EXPTIME":str(nominal//1000),
                                   "DATE-OBS":utc.isoformat().removesuffix("+00:00")})
    if change:
        keywords.update(change)
    layout=ET.Element("xisf")
    loc="attachment:4096:"+str(app["PIXELS"])
    image=ET.SubElement(layout,"Image",geometry="2752:2160:1",sampleFormat="UInt16",
                        imageType="DARK", location=loc)
    for k,v in keywords.items():
        ET.SubElement(image,"FITSKeyword",name=k,value=v)
    xml=ET.tostring(layout)
    prefix=b"XISF0100"+struct.pack("<II",len(xml),0)+xml
    path=frames_dir/name
    with path.open("xb") as file:
        written=w.DWORD()
        handle=msvcrt.get_osfhandle(file.fileno())
        if not kernel.DeviceIoControl(handle,0x000900C4,None,0,None,0,ct.byref(written),None):
            raise ct.WinError(ct.get_last_error())
        file.write(prefix)
        file.truncate(4096+app["PIXELS"]-(1 if truncate else 0))
    with path.open("rb") as file:
        pin=file_digest(file,"sha256").hexdigest()
    return dict(name=name,sha256=pin,headerSha256=sha256(prefix).hexdigest(),
                startMs=time,endMs=time+nominal,exposureMs=nominal,settings=settings,connectionId=connection)

roster=intake["census"](plan,design)
sessions=[]
count=0
for session in (1,2):
    sequence=[]
    start=1000
    clock=datetime(2026,3,session,19,tzinfo=timezone.utc)
    for name,row in roster.items():
        if row["session"]!=session:
            continue
        before,target=(row["priorDuration"],row["targetDuration"]) if "gap" in row else (row["duration"],)*2
        old=f"session-{session}-camera"
        new=old+"-reconnected" if row.get("arm")=="reconnect" else old
        count+=1
        def create(position,duration,connection):
            return fixture(f"synthetic-{count:03d}.xisf",position,duration,connection,clock)
        prior=create(start,before,old)
        pause=plan["gapsMs"][row.get("gap","connection")][0]+100
        cursor=prior["endMs"]+pause
        link=dict(connectMs=prior["endMs"]+500,readyMs=cursor-100) if old!=new else dict(connectMs=None,readyMs=None)
        target_frames=[]
        for _ in range(5):
            count+=1
            item=create(cursor,target,new)
            target_frames.append(item)
            cursor=item["endMs"]+5
        sequence.append(dict(id=name,prior=prior,connection=link,frames=target_frames))
        start=cursor+100
    sessions.append(dict(session=session,startUtc=clock.isoformat(),
                         endUtc=(clock+timedelta(hours=1)).isoformat(),
                         acquisitionLogSha256=sha256(f"fixture log {session}".encode()).hexdigest(),
                         clockAlignmentAttestationSha256=sha256(f"fixture clock {session}".encode()).hexdigest(),
                         cameraIdentityAttestationSha256=plan["cameraIdentityAttestationSha256"],
                         blocks=sequence))
plan_file,telemetry=root/"plan.json",root/"telemetry.json"
plan_file.write_text(json.dumps(plan))
telemetry.write_text(json.dumps(sessions))
checked=app["run"](designfile,plan_file,telemetry,frames_dir)
assert checked["checkedHeaders"]==240
assert checked["maxHeaderStartErrorMs"]==0

clock=datetime(2026,3,1,19,tzinfo=timezone.utc)
def reject(name,expected,change=None,truncate=False,alter=None):
    item=fixture(name,5000,"D1","fixture",clock,change=change,truncate=truncate)
    if alter:
        item.update(alter)
    try:
        app["crosscheck"](frames_dir,item,clock,5,reader)
    except ValueError as exc:
        assert str(exc)==expected,str(exc)
    else:
        raise AssertionError(expected)

reject("wrong-clock.xisf","HEADER_BRIDGE_CLOCK_ALIGNMENT",change={"DATE-OBS":"2026-03-01T19:03:00"})
reject("wrong-scale.xisf","HEADER_BRIDGE_TIME_SCALE",change={"TIMESYS":"TT"})
reject("wrong-exposure.xisf","HEADER_BRIDGE_EXPOSURE",change={"EXPTIME":"2"})
reject("wrong-kind.xisf","HEADER_BRIDGE_SETTINGS",change={"IMAGETYP":"FLAT"})
reject("wrong-header.xisf","HEADER_BRIDGE_HEADER_PIN",alter={"headerSha256":"0"*64})
reject("truncated.xisf","HEADER_BRIDGE_ATTACHMENT",truncate=True)

checked.update(syntheticOriginalsOnly=True,refusals=6,sparseFixturePayloads=True)
with Path(sys.argv[1]).open("x",encoding="utf-8",newline="\n") as out:
    json.dump(checked,out,sort_keys=True,indent=2,allow_nan=False)
    out.write("\n")