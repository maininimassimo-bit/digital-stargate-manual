"""Build and stage the inactive DECam receipt dispatcher."""
from contextlib import ExitStack
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
import re
from uuid import uuid4
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo


HERE=Path(__file__).resolve().parent
BASE=HERE.parent
PREFIX="BKL046-MARS-DECam-"
INNER=PREFIX+"Composizione-R5-Annullabile-20261210"
OUTER=PREFIX+"Fascicolo-Operativo-R5-Custodia-20261210"
OBS=PREFIX+"Launcher-Osservatore-V4-20261210"
INNER_PIN="c9077ec300fc83bc28b53231de4af04f8aaa337eee6fc98bc0441bec2cffe81e"
OUTER_PIN="0ef207e89ff3d6b4b7e61a50c2568a1cf64756e1fd9c5c0ff9a3e9ba607d8a43"
OBSERVER_PIN="97efa967b9f5a3a5a09dea197e9e21590a5f3f50bb1045200f4d076da89c43de"
TOOLS=PREFIX+"Installazione-Avvio-Deployment-R5-Scadenze-20261210/installa-inattivo.py"
TOOLS_PIN="7aa13a2bc5ce58970168e8003564eb07eb15e559a728591f54e2039be36e3ec7"
ENTRY=PREFIX+"Custodia-Firme-R5-20261210/servizio.py"
MEMBER=re.compile(r"BKL046-MARS-DECam-[A-Za-z0-9_-]+/(?:finali/)?[A-Za-z0-9_-][A-Za-z0-9_.-]*")
ROLES={
    "arb":"S-1-5-80-2107307969-1249070866-417315868-676651946-3192977956",
    "rq":"S-1-5-80-1943168923-1566456302-1074728005-3294900435-1105372377",
    "deployment":"S-1-5-80-1971840987-1227746385-4222169090-3446975832-2680377561",
    "operator":"S-1-5-80-726993227-3746257700-2751424190-944329698-1838485362",
}
EXTRAS=(
    ("Dispatch-Ricevute-R5-20261210/emissione.cjs","4150e7460ef99e4c2eb7154579ee6780c07a8ab6bfb9488dbad7c056337fbbac"),
    ("Dispatch-Ricevute-R5-20261210/registro.cjs","e2d0d045613d2de38e65b501d6468aba82c28a5c29c61f9c300b5b49fef7d220"),
    ("Custodia-Firme-R5-20261210/firma.cjs","d1f06ab0c5b1d1f779303a41e3c0eb55c29f346d113c0b61563a02a72cb8f203"),
    ("Custodia-Firme-R5-20261210/ruolo.py","71b6bfb72319005af08cca483ea574ad9d084be3a5de02adbcf7fde1af54589b"),
    ("Emissione-Ricevute-R5-20261210/ricevute.cjs","f6a7e9ed8b74420ec3f9550fc9247493b294b85ba7c38ad6d1b210f70dd03236"),
    ("Launcher-Osservatore-V4-20261210/manifesto.cjs","10a33c32ca215e82eecdb53ecd7b99c2d695c30cb7ab36da3547c4f5cf6fbf39"),
    ("Fascicolo-Differenziale-20261209/finali/soggetto.json","9501c2a3fe6090b5942b7ec6d7de555398abf609af764d553a7ff7268a84c35c"),
    ("Profilo-Nativo-Differenziale-20261209/finali/libreria.js","bdb18a2c039cf7a8ca95340954db7b9b30d5d47550a80a2758a8f9e03fcafef0"),
    ("profilo-Gaia-XSPD-20261203/decam-fragment.xspd","82b7946636ba3be29ae988c9a6af231d88de3f4bb9e0b997ac6fb10e1b34f499"),
    ("Custodia-Profilo-Differenziale-20261209/contratto-profilo.json","fde318d71a14733c05f6aedaffc0891eeaa0849a4ce73c494409ccd3cf0d4986"),
    ("Scadenze-Native-20261209/budget.json","998ce826a46bb0a04d09f0d49f7811d2403cc8f66333880b6730767d90c8474f"),
)


def need(condition,reason):
    if not condition:
        raise ValueError(reason)


def digest(raw):
    return sha256(raw).hexdigest()


def checked(path,pin):
    need(path.resolve(strict=True)==path and path.is_file() and path.stat().st_nlink==1,
         "DECAM_RECEIPT_PACKAGE_FILE")
    raw=path.read_bytes()
    need(digest(raw)==pin,f"DECAM_RECEIPT_PACKAGE_PIN {path.name}")
    return raw


def material():
    frozen=checked(BASE/INNER/"controller-runtime.zip",INNER_PIN)
    review=checked(BASE/OUTER/"manifest-rilascio.json",OUTER_PIN)
    observer=checked(BASE/OBS/"manifest-osservatore.json",OBSERVER_PIN)
    with ZipFile(BytesIO(frozen)) as archive:
        files={name:archive.read(name) for name in archive.namelist()}
    need(len(files)==50,"DECAM_RECEIPT_PACKAGE_BASE_INVENTORY")
    additions={PREFIX+name:pin for name,pin in EXTRAS}
    for row in json.loads(review)["files"]+json.loads(observer)["files"]:
        additions[row["path"]]=row["sha256"]
    additions[OUTER+"/manifest-rilascio.json"]=OUTER_PIN
    additions[OBS+"/manifest-osservatore.json"]=OBSERVER_PIN
    for name,pin in additions.items():
        raw=checked(BASE/name,pin)
        need(name not in files or files[name]==raw,"DECAM_RECEIPT_PACKAGE_UNEQUAL_DUPLICATE")
        files[name]=raw
    files[ENTRY]=checked(BASE/(PREFIX+"Dispatch-Ricevute-R5-20261210")/"servizio.py",
                         "e47acef7c228f6781e0e0fc3b2460fd858d022ddc058ec90b161b5fdb7953424")
    need(all(MEMBER.fullmatch(name) and not name.endswith(".") and 0<len(raw)<=2*1024*1024
             for name,raw in files.items()),"DECAM_RECEIPT_PACKAGE_MEMBER")
    return files


def build():
    files=material()
    manifest={"schema":"BKL046_DECAM_RECEIPT_RUNTIME_R5_V1","entry":ENTRY,"releaseSha256":OUTER_PIN,
              "files":[{"path":name,"length":len(data),"sha256":digest(data)}
                       for name,data in sorted(files.items())]}
    raw=(json.dumps(manifest,sort_keys=True,indent=2)+"\n").encode()
    output=BytesIO()
    with ZipFile(output,"w") as archive:
        for name,data in sorted({"manifest.json":raw,**files}.items()):
            member=ZipInfo(name)
            member.compress_type=ZIP_DEFLATED
            archive.writestr(member,data)
    return raw,output.getvalue()


def inspect(manifest,archive):
    row=json.loads(manifest)
    need(row["schema"]=="BKL046_DECAM_RECEIPT_RUNTIME_R5_V1" and row["entry"]==ENTRY and
         row["releaseSha256"]==OUTER_PIN,"DECAM_RECEIPT_PACKAGE_MANIFEST")
    expected={item["path"]:item for item in row["files"]}
    need(ENTRY in expected and len(expected)==len(row["files"]) and all(MEMBER.fullmatch(name)
         and not name.endswith(".") for name in expected),"DECAM_RECEIPT_PACKAGE_MEMBER")
    with ZipFile(BytesIO(archive)) as bundle:
        names=bundle.namelist()
        need(len(names)==len(set(names)) and set(names)=={"manifest.json",*expected} and
             bundle.read("manifest.json")==manifest,"DECAM_RECEIPT_PACKAGE_ARCHIVE")
        result={}
        for name,item in expected.items():
            need(0<bundle.getinfo(name).file_size==item["length"]<=2*1024*1024,"DECAM_RECEIPT_PACKAGE_SIZE")
            data=bundle.read(name)
            need(digest(data)==item["sha256"],"DECAM_RECEIPT_PACKAGE_HASH")
            result[name]=data
        return result


def helpers():
    path=BASE/TOOLS
    scope={"__name__":"pinned_receipt_staging","__file__":str(path)}
    exec(compile(checked(path,TOOLS_PIN),str(path),"exec"),scope)
    return scope


def compartments(owner):
    need(re.fullmatch(r"S-1-(?:5-32-544|5-21-(?:[0-9]+-){3}[0-9]+)",owner),"DECAM_RECEIPT_PACKAGE_PRINCIPALS")
    fixed=f"O:{owner}D:P(A;OICI;FA;;;SY)(A;OICI;FA;;;{owner})"
    shared=fixed+"".join(f"(A;OICI;0x1200a9;;;{sid})" for sid in ROLES.values())
    layout={"":shared,"roles":shared}
    for role,sid in ROLES.items():
        prefix=f"roles/{role}"
        read=fixed+f"(A;OICI;0x1200a9;;;{sid})"
        for name in ("","/inbox","/approved"):
            layout[prefix+name]=read
        for name,leaf_mask in (("outbox","0x13019f"),("consumed","0x12019f")):
            layout[f"{prefix}/{name}"]=fixed+(f"(A;;0x1200ab;;;{sid})(A;OIIO;{leaf_mask};;;{sid})"
                                                   f"(A;OIIO;{leaf_mask};;;S-1-3-4)")
    return layout


def stage(parent,manifest,archive,*,owner,verify_fixture):
    expected_manifest,expected_archive=build()
    need(manifest==expected_manifest and archive==expected_archive,"DECAM_RECEIPT_PACKAGE_STAGE_PINS")
    files=inspect(manifest,archive)
    helper=helpers()
    ship,api=(helper["load"](helper[key]) for key in ("SHIP","ACCESS"))
    target=parent/"receipt-r5"
    pending=parent/(".receipt-r5-"+uuid4().hex)
    layout=compartments(owner)
    with ExitStack() as stack:
        _,fence=stack.enter_context(ship["retained"](parent))
        need(not os.path.lexists(target),"DECAM_RECEIPT_PACKAGE_EXISTS")
        for name,sddl in layout.items():
            helper["create"](pending/name,sddl,api)
        for name,data in {"manifest.json":manifest,**files}.items():
            helper["write_once"](pending/name,data)

        def verify(path):
            for name,sddl in layout.items():
                with ship["retained"](path/name) as (handle,confirm):
                    helper["verify_acl"](handle,sddl,api)
                    confirm()
            for name,data in {"manifest.json":manifest,**files}.items():
                checked(path/name,digest(data))
            fence()

        verify(pending)
        verify_fixture(pending)
        fence()
        pending.rename(target)
        verify(target)
    return target


if __name__=="__main__":
    manifest,archive=build()
    need((manifest,archive)==build(),"DECAM_RECEIPT_PACKAGE_REBUILD")
    for name,data in (("manifest-runtime.json",manifest),("receiver-runtime.zip",archive)):
        file=HERE/name
        if file.exists():
            need(file.read_bytes()==data,"DECAM_RECEIPT_PACKAGE_OUTPUT_EXISTS")
        else:
            with file.open("xb") as writer:
                writer.write(data)
    print(json.dumps({"files":len(inspect(manifest,archive)),"manifestSha256":digest(manifest),
                      "archiveSha256":digest(archive),"deterministic":True}))
