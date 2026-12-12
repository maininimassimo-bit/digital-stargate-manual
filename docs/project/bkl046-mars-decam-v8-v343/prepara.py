from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

root=Path(__file__).parent
base=root.parent
H=Path("U:/coordinatore-r4-bkl046")
node=Path(sys.argv[1])
previous=base/"BKL046-MARS-DECam-descrittore-Gaia-v2"
historical_profile=base/"BKL046-MARS-DECam-Gaia-slot-v1"/"riscontro-profilo.json"
v342=base/"BKL046-MARS-materiali-DSG-Shared-v342"
old_zip_name="BKL046-MARS-DECam-Gaia-guard-v1.zip"
new_zip_name="BKL046-MARS-DECam-Gaia-guard-v2.zip"
old_lib_pin="598c0e9195a91405626077316910c2697252f49aae4a3f2ad9126a3c1b672d19"
new_lib_pin="f9c2a7fd00474cea7d7d7c24d53c85d6e95e84069e525cf7ac7c4931c6f7af94"
old_zip_pin="f4093654057aba70df49bae191ff31bbf316aeac58502cccbed0577a5b65db13"
old_plan_pin="b198d0fb80400fd98615cdbbf3e92db25bb23d3bb35f92714d48dbf6747cdb77"
old_material_pin="af1db7555b064fd7438a984e02c09aa127995941d95041f773f805e09b2d44cc"
old_profile_pin="ed7d73f55d7a9d05dc8f7fb5622d57528eb1ab61a3e14198ee836ba543ef1546"

def need(ok,msg):
    if not ok:
        raise ValueError(msg)
def digest(raw):
    return sha256(raw).hexdigest()
def pinned(path,pin):
    raw=path.read_bytes()
    need(digest(raw)==pin,"Pin differs: "+str(path))
    return raw
def encode(value):
    return (json.dumps(value,indent=2,sort_keys=True,allow_nan=False)+"\n").encode()
def write(path,raw):
    with path.open("xb") as f:
        f.write(raw)
    return digest(raw)
def one(raw,old,new):
    need(raw.count(old)==1,"Unexpected binding count: "+str(old))
    return raw.replace(old,new)

plan=json.loads(pinned(previous/"descrittore-candidato-Gaia-v2.json",old_plan_pin))
readback=json.loads(pinned(v342/"riscontro.json","00b8e34a7ebdaa99e6603a8933e6df6841c25ffd4f70cd3d1187b27a34cd1c69"))
proof=readback["proof"]
need(proof["planSha256"]==old_plan_pin and not proof["materialBlockers"] and
     readback["ordinarySettingsMatchHistorical"] and readback["slot221Absent"],"Unusable v342 evidence")
with ZipFile(H/old_zip_name) as z:
    pinned(H/old_zip_name,old_zip_pin)
    old={n:z.read(n) for n in z.namelist()}
inventory=json.loads(old["sha256.json"])
need(set(inventory)==set(old)-{"sha256.json"} and
     all(digest(old[n])==p for n,p in inventory.items()),"Guard archive inventory")
guard=root/"guard"
guard.mkdir()
for name in ("gaia-guard.js","produttore.js"):
    write(guard/name,old[name])
assembler=one(old["assembla.py"],b"#engine ECMA6",b"#engine v8")
write(guard/"assembla.py",assembler)
subprocess.run([sys.executable,"-I","-S","-B",str(guard/"assembla.py"),str(H),str(guard/"assemblaggio")],
               check=True,timeout=15)
lib=(guard/"assemblaggio/libreria-decam.js").read_bytes()
lib_report=(guard/"assemblaggio/riscontro-assemblaggio.json").read_bytes()
need(lib==pinned(v342/"libreria-decam-candidata.js",new_lib_pin) and
     lib==one(old["assemblaggio/libreria-decam.js"],b"#engine ECMA6",b"#engine v8"),"Library changed outside header")
need(json.loads(lib_report)["sourceFiles"]==json.loads(old["assemblaggio/riscontro-assemblaggio.json"])["sourceFiles"],"Assembly inputs changed")
body=guard/"corpo-sintassi.js"
write(body,lib.split(b"\n",1)[1])
subprocess.run([str(node),"--check",str(body)],check=True,timeout=10)
updated={**old,"assembla.py":assembler,"assemblaggio/libreria-decam.js":lib,
         "assemblaggio/riscontro-assemblaggio.json":lib_report}
updated["sha256.json"]=encode({n:digest(r) for n,r in updated.items() if n!="sha256.json"})
archive=root/new_zip_name
with ZipFile(archive,"x") as z:
    for name,payload in sorted(updated.items()):
        file=ZipInfo(name,(1980,1,1,0,0,0))
        file.compress_type=ZIP_DEFLATED
        z.writestr(file,payload)
with ZipFile(archive) as z:
    need({n:z.read(n) for n in z.namelist()}==updated,"Guard archive readback")
guard_pin=digest(archive.read_bytes())
need(plan["archives"].pop(old_zip_name)==old_zip_pin,"Original archive pin")
plan["archives"][new_zip_name]=guard_pin
lib_member,=[x for x in plan["members"] if x["label"]=="PjsrLibrary"]
need((lib_member["archive"],lib_member["sha256"])==(old_zip_name,old_lib_pin),"Original member pin")
lib_member.update(archive=new_zip_name,sha256=new_lib_pin)
plan["pjsrLibrarySha256"]=new_lib_pin
plan_pin=write(root/"descrittore-candidato-Gaia-v3.json",encode(plan))

need(proof["archives"].pop(old_zip_name)["sha256"]==old_zip_pin,"Readback guard pin")
proof["archives"][new_zip_name]={"sha256":guard_pin,"byteLength":archive.stat().st_size}
need(proof["members"]["PjsrLibrary"]["sha256"]==old_lib_pin,"Readback library pin")
proof["members"]["PjsrLibrary"]={"sha256":new_lib_pin,"byteLength":len(lib)}
proof.update(planSha256=plan_pin,gaiaRoot=str(H/"Gaia-DR3-SP-PixInsight-small-1.0.0"),isolatedProfileBound=False)
material_pin=write(root/"riscontro-materiali-candidato.json",encode(proof))
profile=json.loads(pinned(historical_profile,old_profile_pin))
profile.update(descriptorSha256=plan_pin,materialReportSha256=material_pin)
profile_pin=write(root/"riscontro-profilo-candidato.json",encode(profile))

staged={}
def clone(subdir,oldpath,change):
    destination=root/subdir/oldpath.name
    destination.parent.mkdir(exist_ok=True)
    raw=oldpath.read_bytes()
    edited=change(raw)
    pin=write(destination,edited)
    if destination.suffix==".py":
        compile(edited,str(destination),"exec")
    elif destination.suffix==".cjs":
        subprocess.run([str(node),"--check",str(destination)],check=True,timeout=10)
    staged[destination.relative_to(root).as_posix()]=[digest(raw),pin]
    return destination,pin

def pin3(raw):
    for old,new in ((old_plan_pin,plan_pin),(old_material_pin,material_pin),(old_profile_pin,profile_pin)):
        raw=one(raw,old.encode(),new.encode())
    return raw

parent_path,parent_pin=clone("parent",base/"BKL046-MARS-DECam-Gaia-parent-entry-v1/ingresso.py",
    lambda raw:one(pin3(raw),b"BASE=ROOT.parent",b"BASE=ROOT.parent.parent"))
clone("preflight",base/"BKL046-MARS-DECam-Gaia-preflight-comune-v1/preflight_comune.py",pin3)
clone("avvio",base/"BKL046-MARS-DECam-Gaia-avvio-v1/avvio_gaia.py",
    lambda raw:one(one(one(raw,old_plan_pin.encode(),plan_pin.encode()),
                       b"BASE=HERE.parent",b"BASE=HERE.parent.parent"),b"#engine ECMA6",b"#engine v8"))
launch_old=base/"BKL046-MARS-DECam-Gaia-launcher-v2"
for name in ("autorita.cjs","sessione.cjs"):
    clone("launcher",launch_old/name,lambda raw:one(raw,old_plan_pin.encode(),plan_pin.encode()))
parent_old="0de69e988db2c184ed0b95f3d73400b5767848a18181244efdea9830daddf8dc"
need(staged["parent/ingresso.py"][0]==parent_old,"Launcher parent source pin")
clone("launcher",launch_old/"launcher.cjs",
      lambda raw:one(one(raw,b"O:/BKL046-MARS-DECam-Gaia-parent-entry-v1/ingresso.py",
                         parent_path.as_posix().encode()),parent_old.encode(),parent_pin.encode()))
for name in ("consumo.cjs","fiducia.cjs","ponte.cjs","protocollo.cjs","trasporto.cjs","verifica-r4.cjs"):
    clone("launcher",launch_old/name,lambda raw:raw)
verifier=(previous/"preflight.py").read_bytes()
for old,new in ((old_lib_pin,new_lib_pin),(old_zip_pin,guard_pin),(old_zip_name,new_zip_name)):
    need(old.encode() in verifier,"Missing verifier pin")
    verifier=verifier.replace(old.encode(),new.encode())
clone("materiali",previous/"preflight.py",lambda _raw:verifier)

report={"schema":"BKL046_MARS_DECAM_ENGINE_V8_REPIN_V1","descriptorSha256":plan_pin,
        "guardArchiveSha256":guard_pin,"librarySha256":new_lib_pin,"materialReportSha256":material_pin,
        "profileSha256":profile_pin,"parentSha256":parent_pin,"files":staged,"sourceEvidenceSha256":digest((v342/"riscontro.json").read_bytes()),
        "nativeDataUnchanged":True,"startupEngineGenerated":"v8","productionTrustEnrolled":False,
        "jointNativeLauncherQualified":False,"admissionRequested":False,"scientificClosures":0}
write(root/"riscontro.json",encode(report))
print(json.dumps({k:v for k,v in report.items() if k!="files"}))