from hashlib import file_digest,sha256
import json
from pathlib import Path
import runpy
import shutil
import socket
from subprocess import check_output
import sys
from zipfile import ZipFile

here=Path(__file__).parent
material=Path("O:/BKL046-MARS-DECam-descrittore-Gaia-v2")
storage=Path("U:/coordinatore-r4-bkl046")
binroot=Path("C:/Program Files/PixInsight/bin")
r4=Path("K:/DigitalStarGate/pixinsight-coordination-20261114-r1")
prefs=Path("C:/Users/DSGSetup/AppData/Roaming/Pleiades")
def require(ok,msg):
    if not ok:
        raise ValueError(msg)
def pinned(path,pin):
    raw=Path(path).read_bytes()
    require(sha256(raw).hexdigest()==pin,"Pin differs: "+str(path))
    return raw
def hash_path(path):
    with path.open("rb") as f:
        return file_digest(f,"sha256").hexdigest()
def process_ids():
    ps=r"C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe"
    shell="@(Get-Process PixInsight -ErrorAction SilentlyContinue | Select-Object -ExpandProperty Id) | ConvertTo-Json -Compress"
    answer=check_output([ps,"-NoProfile","-NonInteractive","-Command",shell],timeout=10).strip()
    if not answer:
        return []
    value=json.loads(answer)
    return value if isinstance(value,list) else [value]
def profile():
    return {f.name:hash_path(f) for f in sorted(prefs.glob("*.settings"))}

require(socket.gethostname().upper()=="DSG-SHARED","Wrong host")
plan=pinned(material/"descrittore-candidato-Gaia-v2.json","b198d0fb80400fd98615cdbbf3e92db25bb23d3bb35f92714d48dbf6747cdb77")
source=material/"preflight.py"
ns={"__name__":"pinned_materials"}
exec(compile(pinned(source,"3f47c215acb28ccb6bf6188492fdf5f0497c2ceecbbbcd8b058118a75ff4bd39"),str(source),"exec"),ns)
registry=r4/"state"/"active.json"
before=registry.read_bytes()
require(json.loads(before)["reservation"]=="4cbfc473-7bd6-4314-a58c-92728127a9e8","Reservation changed")
initial=profile()
require(not process_ids(),"PixInsight already running")
require("core-001-pxi.settings" in initial and "core-221-pxi.settings" not in initial,"Slot occupied or profile absent")
locations={name:binroot/name for name in ("PixInsight.exe","ImageCalibration-pxm.dll",
           "MultiscaleProcessing-pxm.dll","Gaia-pxm.dll","Qt6Core.dll")}
locations.update({name:r4/name for name in ("CURRENT.json","MANIFEST-R4.json","coordinator.py")})
locations["MARS"]=storage/"MARS-DR2-download"/"MARS-DR2-1.0.3-s08.xmars"
print("Verifica archivi, runtime e cataloghi",flush=True)
proof=ns["inspect"](raw_plan=plan,archive_root=storage,runtime_locations=locations,
                    gaia_root=storage/"Gaia-DR3-SP-PixInsight-small-1.0.0")
require(not proof["materialBlockers"],"Material blockers")
doc=json.loads(plan)
library=next(x for x in doc["members"] if x["label"]=="PjsrLibrary")
with ZipFile(storage/library["archive"]) as z:
    body=z.read(library["name"]).decode("utf-8-sig")
engines=sorted({line.strip() for line in body.splitlines() if line.lstrip().startswith("#engine")})
require(initial==profile() and before==registry.read_bytes(),"Profile or registry became different")
require(not process_ids(),"PixInsight process present at readback")
release=registry.parent/(json.loads(before)["reservation"]+"-released.json")
require(not release.exists(),"Unexpected release")
historical=Path("O:/BKL046-MARS-DECam-Gaia-slot-v1/riscontro-profilo.json")
old=json.loads(historical.read_bytes())["existingSettingsSha256"]
output={"schema":"BKL046_MARS_MATERIALS_CURRENT_READBACK_V342","proof":proof,
        "gaiaDatasetBytes":sum(x["byteLength"] for x in proof["gaiaDr3Sp"]),
        "marsDatasetBytes":proof["runtime"]["MARS"]["byteLength"],"ordinarySettingsCount":len(initial),
        "ordinarySettingsMatchHistorical":initial==old,"slot221Absent":True,
        "pjsrEmbeddedEngineDirectives":engines,"r4ActiveSha256":sha256(before).hexdigest(),
        "r4ActiveReservation":json.loads(before)["reservation"],"r4ReleaseExists":False,
        "v12ProtectedProgramInstalled":Path("C:/Program Files/DSG-MARS-UI-v12").is_dir(),
        "recoveryProtectedProgramInstalled":Path("C:/Program Files/DSG-MARS-Recovery-4cbfc473").is_dir(),
        "freeBytes":{x:shutil.disk_usage(x+":/").free for x in ("K","O","U")},
        "scientificClosures":0,"slotNativelyQualified":False}
raw=(json.dumps(output,indent=2,sort_keys=True,allow_nan=False)+"\n").encode()
with Path(sys.argv[1]).open("xb") as f:
    f.write(raw)
print(sha256(raw).hexdigest(),output["gaiaDatasetBytes"],output["ordinarySettingsMatchHistorical"],engines)