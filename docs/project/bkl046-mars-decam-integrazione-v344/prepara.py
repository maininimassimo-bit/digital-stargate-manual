from hashlib import sha256
import json
from pathlib import Path
import sys

root=Path(__file__).parent
base=root.parent
v343=base/"BKL046-MARS-DECam-descrittore-Gaia-v3"
old_lifecycle=base/"BKL046-MARS-DECam-Gaia-lifecycle-v1"
old_preflight=base/"BKL046-MARS-DECam-Gaia-preflight-comune-v1"

def digest(raw):
    return sha256(raw).hexdigest()
def need(ok,message):
    if not ok:
        raise ValueError(message)
def read(path,pin):
    raw=path.read_bytes()
    need(digest(raw)==pin,"Pin changed "+str(path))
    return raw
def one(source,old,new):
    need(source.count(old)==1,"Unexpected binding count "+old)
    return source.replace(old,new)
def output(relative,raw):
    path=root/relative
    path.parent.mkdir(exist_ok=True)
    with path.open("xb") as f:
        f.write(raw)
    if path.suffix==".py":
        compile(raw,str(path),"exec")
    return digest(raw)

report=json.loads((v343/"riscontro.json").read_bytes())
need(report["descriptorSha256"]=="87de96a7244cae86df004de20f01e372c4c9ccc5421d292d11b8cec9c3fe5b32","Descriptor version")
path_pin=lambda name:report["files"][name][1]
name343=v343.name
name344=root.name

lifecycle=read(old_lifecycle/"lifecycle_gaia.py","5b6628a5adc40d53aeaef0b4bde3b35dcb088f06f648851569d0faf1ad0ba323").decode()
lifecycle=one(lifecycle,"BASE=ROOT.parent","BASE=ROOT.parent.parent")
lifecycle=one(lifecycle,"source=BASE/('BKL046-MARS-DECam-Gaia-'+suffix)","source=BASE/suffix")
for old,new in (("parent-R4-v1/original_parent.py","BKL046-MARS-DECam-Gaia-parent-R4-v1/original_parent.py"),
                ("chiusura-v1/chiusura_gaia.py","BKL046-MARS-DECam-Gaia-chiusura-v1/chiusura_gaia.py"),
                ("avvio-v1/avvio_gaia.py",f"{name343}/avvio/avvio_gaia.py"),
                ("preflight-comune-v1/preflight_comune.py",f"{name343}/preflight/preflight_comune.py")):
    lifecycle=one(lifecycle,old,new)
for old,new in (("1205f9eb4b43007c83adb0c84fd5dab4fa932863cca187d691a8860b137a5514",path_pin("avvio/avvio_gaia.py")),
                ("3566a00b133083f6e0670d434f83e6fa5759596fd2d0fe3bf9ac64219f27b69f",path_pin("preflight/preflight_comune.py"))):
    lifecycle=one(lifecycle,old,new)
lifecycle=one(lifecycle,"PINS={","""PINS={
    'BKL046-MARS-DECam-Gaia-preflight-comune-v1/custodia_gaia.py':'8af29ef24395b2a8c3d053a9000eb4d4a4a86425ff953c50e9bce74f3ea1797d',
    'BKL046-MARS-DECam-Gaia-preflight-comune-v1/custodia_preferenze.py':'a42f265700132f4d679cdbcc598a2c37065c737596854e8e5ada3babb07f7bde',""")
lifecycle=one(lifecycle,"from preflight_comune import QualificationPreflight,DESCRIPTOR_PIN",
    """from preflight_comune import QualificationPreflight,DESCRIPTOR_PIN
from avvio_gaia import DESCRIPTOR as START_DESCRIPTOR
if DESCRIPTOR_PIN!=START_DESCRIPTOR:
    raise ValueError('GAIA_LIFECYCLE_DESCRIPTOR_DRIFT')""")
lifecycle_pin=output("lifecycle/lifecycle_gaia.py",lifecycle.encode())

parent=read(v343/"parent/ingresso.py",path_pin("parent/ingresso.py")).decode()
parent=one(parent,"BKL046-MARS-DECam-Gaia-lifecycle-v1/lifecycle_gaia.py",f"{name344}/lifecycle/lifecycle_gaia.py")
parent=one(parent,"5b6628a5adc40d53aeaeF0b4bde3b35dcb088f06f648851569d0faf1ad0ba323",lifecycle_pin)
parent=one(parent,"descrittore-candidato-Gaia-v2.json","descrittore-candidato-Gaia-v3.json")
parent=one(parent,"riscontro-materiali.json","riscontro-materiali-candidato.json")
parent_pin=output("parent/ingresso.py",parent.encode())

launcher_files={}
for name in sorted(p.name for p in (v343/"launcher").glob("*.cjs")):
    raw=read(v343/"launcher"/name,path_pin("launcher/"+name))
    if name=="launcher.cjs":
        s=one(raw.decode(),f"O:/{name343}/parent/ingresso.py",f"O:/{name344}/parent/ingresso.py")
        raw=one(s,path_pin("parent/ingresso.py"),parent_pin).encode()
    launcher_files[name]=output("launcher/"+name,raw)
need("const productionTrustSha256 = null;" in (root/"launcher/fiducia.cjs").read_text(),"Unintended trust activation")

life_test=(old_lifecycle/"collauda.py").read_text()
life_test=one(life_test,"import lifecycle_gaia as g","""import lifecycle_gaia as g
import avvio_gaia, preflight_comune
assert g.DESCRIPTOR_PIN==avvio_gaia.DESCRIPTOR==preflight_comune.DESCRIPTOR_PIN
assert Path(avvio_gaia.__file__).parent.parent.name=='BKL046-MARS-DECam-descrittore-Gaia-v3'
assert Path(preflight_comune.__file__).parent.parent.name=='BKL046-MARS-DECam-descrittore-Gaia-v3'
assert g.DESCRIPTOR_PIN=='87de96a7244cae86df004de20f01e372c4c9ccc5421d292d11b8cec9c3fe5b32'""")
life_test=one(life_test,"verify_reviewed_trial=lambda *_:case!='unreviewed'","verify_reviewed_trial=lambda desc,*_:desc==g.DESCRIPTOR_PIN and case!='unreviewed'")
output("lifecycle/collauda.py",life_test.encode())
test=(old_preflight/"collauda.py").read_text()
test=one(test,"sys.path.insert(0,str(root))",f"sys.path[:0]=[str(root),{str(old_preflight)!r}]")
test=one(test,"descrittore-candidato-Gaia-v2.json","descrittore-candidato-Gaia-v3.json")
test=one(test,"riscontro-materiali.json","riscontro-materiali-candidato.json")
test=one(test,"b198d0fb80400fd98615cdbbf3e92db25bb23d3bb35f92714d48dbf6747cdb77",report["descriptorSha256"])
test=one(test,"(root/'riscontro.json').write_text","(Path(__file__).parent/'riscontro.json').write_text")
output("preflight/collauda.py",test.encode())
pin={"schema":"BKL046_MARS_DECAM_V8_LIFECYCLE_BINDING_V1","descriptorSha256":report["descriptorSha256"],
     "lifecycleSha256":lifecycle_pin,"parentSha256":parent_pin,"launcherSha256":launcher_files["launcher.cjs"],
     "avvioSha256":path_pin("avvio/avvio_gaia.py"),"preflightSha256":path_pin("preflight/preflight_comune.py"),
     "launcherFiles":launcher_files,"trustEnrolled":False,"admissionRequested":False}
raw=(json.dumps(pin,indent=2,sort_keys=True)+"\n").encode()
print(output("manifest-candidato.json",raw))