"""Build the corrected, unapproved DECam v343 dependency wiring and test imports only."""
import ast
import ctypes
from hashlib import sha256
import json
from pathlib import Path
import runpy
import subprocess as sp
import sys
import zipfile

OLD = "BKL046-MARS-DECam-descrittore-Gaia-v3"
NEW = "BKL046-MARS-DECam-v343-cablaggio-r3-20261203"
LIFECYCLE = "BKL046-MARS-DECam-Gaia-lifecycle-v1/lifecycle_gaia.py"
DESCRIPTOR = "87de96a7244cae86df004de20f01e372c4c9ccc5421d292d11b8cec9c3fe5b32"
MATERIALS = "6472470207c412d36df3c3280d5a207be30b7bf04d0c1686412bdfc912ceb340"
PROFILE = "ff7933337467d6b434da5dd003bb700d4f21306d42f811b93acac23c23df6297"
OLD_PARENT = "77a56df80de29a36e51a72422cdf40f95edb2c5583ff391016c0de97b6507e0d"
OLD_LIFE = "5b6628a5adc40d53aeaef0b4bde3b35dcb088f06f648851569d0faf1ad0ba323"
OLD_LAUNCHER = "d232d84caf1257ebeb9746a22e609be4f09e3a9dafc705addd1c968a979aa8e6"
PREFLIGHT = "b6e892715ccedd2600b311aa83f6c918e95516d819f98dd7f9baa408bdd59bdb"
NATIVE = "9d3cffbf38b1a100012b612737913319d310dd493f9c78bc9b17f39cb98429fa"


def require(ok, label):
    if not ok:
        raise ValueError(label)


def digest(raw):
    return sha256(raw).hexdigest()


def read(path, pin):
    raw=path.read_bytes()
    require(digest(raw)==pin,"SOURCE_PIN:"+path.name)
    return raw


def once(raw, old, new):
    require(raw.count(old)==1,"SOURCE_PATCH_SCOPE:"+old)
    return raw.replace(old,new)


def emitter(output, members):
    def write(name, raw):
        dest=output/name
        dest.parent.mkdir(exist_ok=True,parents=True)
        with dest.open("xb") as stream:
            stream.write(raw)
        members[name]=digest(raw)
        return members[name]
    return write


def build(base, target, node, profile_root, package):
    require(target==base/NEW and target.drive.upper()=="O:","OUTPUT_SCOPE")
    old=base/OLD
    target.mkdir()
    members={}
    write=emitter(target,members)
    for name,pin in (
        ("descrittore-candidato-Gaia-v3.json",DESCRIPTOR),("riscontro-materiali-candidato.json",MATERIALS),
        ("riscontro-profilo-candidato.json",PROFILE),("preflight/preflight_comune.py",PREFLIGHT),
        ("avvio/avvio_gaia.py",NATIVE)):
        write(name,read(old/name,pin))
    life=read(base/LIFECYCLE,OLD_LIFE).decode()
    life=once(life,"BASE=ROOT.parent","BASE=ROOT.parent.parent")
    life=once(life,"'parent-R4-v1/original_parent.py'","'BKL046-MARS-DECam-Gaia-parent-R4-v1/original_parent.py'")
    life=once(life,"'chiusura-v1/chiusura_gaia.py'","'BKL046-MARS-DECam-Gaia-chiusura-v1/chiusura_gaia.py'")
    life=once(life,"'avvio-v1/avvio_gaia.py':'1205f9eb4b43007c83adb0c84fd5dab4fa932863cca187d691a8860b137a5514'",
              f"'{NEW}/avvio/avvio_gaia.py':'{NATIVE}'")
    life=once(life,"'preflight-comune-v1/preflight_comune.py':'3566a00b133083f6e0670d434f83e6fa5759596fd2d0fe3bf9ac64219f27b69f'",
              f"'{NEW}/preflight/preflight_comune.py':'{PREFLIGHT}'")
    life=once(life,"BASE/('BKL046-MARS-DECam-Gaia-'+suffix)","BASE/suffix")
    life=once(life,"PINS={","PINS={\n    'BKL046-MARS-DECam-Gaia-custodia-v1/custodia_gaia.py':'8af29ef24395b2a8c3d053a9000eb4d4a4a86425ff953c50e9bce74f3ea1797d',")
    life_pin=write("lifecycle/lifecycle_gaia.py",life.encode())
    parent=read(old/"parent/ingresso.py",OLD_PARENT).decode()
    parent=once(parent,LIFECYCLE,f"{NEW}/lifecycle/lifecycle_gaia.py")
    parent=once(parent,"'5b6628a5adc40d53aeaeF0b4bde3b35dcb088f06f648851569d0faf1ad0ba323'.lower()",f"'{life_pin}'")
    parent=once(parent,"'descrittore-candidato-Gaia-v2.json'","'descrittore-candidato-Gaia-v3.json'")
    parent=once(parent,"'riscontro-materiali.json'","'riscontro-materiali-candidato.json'")
    entry_pin=write("parent/ingresso.py",parent.encode())
    launcher=read(old/"launcher/launcher.cjs",OLD_LAUNCHER).decode()
    launcher=once(launcher,f"O:/{OLD}/parent/ingresso.py",f"O:/{NEW}/parent/ingresso.py")
    launcher=once(launcher,OLD_PARENT,entry_pin)
    write("launcher/launcher.cjs",launcher.encode())
    for name in ("autorita","consumo","fiducia","ponte","protocollo","sessione","trasporto","verifica-r4"):
        rel=f"launcher/{name}.cjs"
        write(rel,(old/rel).read_bytes())
    for name in members:
        if name.endswith(".cjs"):
            sp.run([str(node),"--check",str(target/name)],check=True,timeout=10)
        if name.endswith(".py"):
            compile((target/name).read_bytes(),name,"exec")
    entry=runpy.run_path(str(target/"parent/ingresso.py"))
    life_scope=entry["GaiaQualification"].run.__globals__
    preflight=life_scope["QualificationPreflight"].__init__.__globals__
    native=life_scope["GaiaNativeStart"].start.__globals__
    require(Path(preflight["__file__"])==target/"preflight/preflight_comune.py"
            and Path(native["__file__"])==target/"avvio/avvio_gaia.py"
            and life_scope["DESCRIPTOR_PIN"]==native["DESCRIPTOR"]==preflight["DESCRIPTOR_PIN"]==DESCRIPTOR,
            "RESOLVED_WRONG_REVISION")
    source=ast.parse((target/"avvio/avvio_gaia.py").read_bytes())
    literals=[n.value for n in ast.walk(source) if isinstance(n,ast.Constant) and isinstance(n.value,bytes)]
    require(b"#engine v8\n" in literals and not any(b"#engine ECMA6" in item for item in literals),
            "ENGINE_NOT_REPINNED")
    for name,pin in (("descrittore-candidato-Gaia-v3.json",DESCRIPTOR),
                     ("riscontro-materiali-candidato.json",MATERIALS),("riscontro-profilo-candidato.json",PROFILE)):
        entry["pinned"](target/name,pin)
    readlocks,safe=entry["load_windows_locks"](package)
    _,api=entry["load_windows_io"](package)
    settings=preflight["SettingsCustody"](raw_profile=(target/"riscontro-profilo-candidato.json").read_bytes(),
                 profile_pin=PROFILE,root=profile_root,assert_scope=lambda:True,locks=readlocks,safe_path=safe)
    settings.acquire()
    denied={}
    try:
        require(settings.arguments()==("--new=221","--automation-mode","--no-startup-check-updates"),"SLOT_ARGS")
        models=json.loads((target/"riscontro-profilo-candidato.json").read_bytes())
        for name in models["existingSettingsSha256"]:
            handle=api.dll.CreateFileW(str(profile_root/name),0x40000000,7,None,3,0,None)
            if handle not in {None,ctypes.c_void_p(-1).value}:
                api.close(handle)
                raise ValueError("ORDINARY_PROFILE_WRITABLE")
            denied[name]=ctypes.get_last_error()
        require(list(denied.values())==[32,32],"WRITE_SHARE")
    finally:
        settings.release(assert_original_exit=lambda:True)
    require(not (profile_root/"core-221-pxi.settings").exists(),"SLOT_CREATED")
    record={"schema":"BKL046_MARS_DECAM_V343_WIRING_CANDIDATE_V1","descriptorSha256":DESCRIPTOR,
            "priorWrongMaterialNamesCorrected":True,"priorLifecycleV2ModulesRebound":True,
            "resolvedPreflightSha256":PREFLIGHT,"resolvedNativeGeneratorSha256":NATIVE,
            "settingsWriteOpenRefusedWin32":denied,"slot221AbsentAfterTest":True,
            "canonicalAdmission":False,"pixInsightStarted":False,"approvedForDeployment":False,
            "members":members}
    write("riscontro.json",(json.dumps(record,sort_keys=True,indent=2)+"\n").encode())
    with zipfile.ZipFile(target/"sorgenti-candidate.zip","x",compression=zipfile.ZIP_DEFLATED) as archive:
        for name,dig in sorted(members.items()):
            archive.writestr(zipfile.ZipInfo(name),read(target/name,dig))
    with zipfile.ZipFile(target/"sorgenti-candidate.zip") as archive:
        require(set(archive.namelist())==set(members),"ARCHIVE_SCOPE")
        for name,pin in members.items():
            require(digest(archive.read(name))==pin,"ARCHIVE_PIN:"+name)


if __name__=="__main__":
    build(*(Path(x) for x in sys.argv[1:]))
