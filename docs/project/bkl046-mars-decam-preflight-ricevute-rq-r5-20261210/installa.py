"""Place the activator and its layout code inside the protected receipt runtime."""
from contextlib import ExitStack
import ctypes as ct
from hashlib import sha256
import json
from pathlib import Path
import socket
import sys


ROOT = Path(__file__).resolve().parent
BASE = ROOT.parent
PACKAGE = ("BKL046-MARS-DECam-Servizio-Verdetti-R5-20261210/pacchetto.py",
           "5cf1cdee169de2a0c780228626a6f54b8067ecc87310e10a99125f66cea9d39b")
ACTIVATOR_PIN = "e508dd55f4d97395fcc9eab5cc307de4c40002b7453375045a2756f690bb5a89"
LAYOUT = ("BKL046-MARS-DECam-Distribuzione-Ricevute-R5-20261210/pacchetto.py",
          "655b0ea8735d2bb229275123b7f9048c8d143192921535a974bdd441df2c46b2")
ARCHIVE_PIN = "140caf148acd5d64e22c93a4553e3fd20c34e7eb205ce9cab9238d164e34cae6"
ROLES = ("BKL046-MARS-DECam-Custodia-Firme-R5-20261210/ruolo.py",
         "71b6bfb72319005af08cca483ea574ad9d084be3a5de02adbcf7fde1af54589b")


def load(path,pin):
    raw=path.read_bytes()
    if path.resolve(strict=True)!=path or path.stat().st_nlink!=1 or sha256(raw).hexdigest()!=pin:
        raise ValueError("DECAM_RECEIPT_ADMIN_INSTALL_PIN")
    scope={"__name__":"pinned_receipt_admin_install","__file__":str(path)}
    exec(compile(raw,str(path),"exec"),scope)
    return scope


def install(parent,owner):
    activation=load(ROOT/"avvia.py",ACTIVATOR_PIN)
    api=load(BASE/PACKAGE[0],PACKAGE[1])["runtime"]()
    tools=api["helpers"]()
    ship,access=(tools["load"](tools[key]) for key in ("SHIP","ACCESS"))
    ops=activation["load"](activation["HELPER"])
    roles=activation["load"](ROLES)["ROLES"]
    package=BASE/Path(PACKAGE[0]).parent
    manifest=api["checked"](package/"manifest-runtime.json",activation["MANIFEST"])
    archive=api["checked"](package/"receiver-runtime.zip",ARCHIVE_PIN)
    admin_acl=f"O:{owner}D:P(A;OICI;FA;;;SY)(A;OICI;FA;;;{owner})"
    admin_sources={"avvia.py":api["checked"](ROOT/"avvia.py",ACTIVATOR_PIN),
                   "layout.py":api["checked"](BASE/LAYOUT[0],LAYOUT[1]),
                   "preflight.cjs":api["checked"](ROOT/"preflight.cjs",activation["PREFLIGHT_PIN"])}
    with ExitStack() as stack:
        _,fence=stack.enter_context(ship["retained"](parent))
        stack.enter_context(ops["lock"](parent/"receipt-install.lock",access))
        activation["need"](not any(parent.glob(".receipt-r5-*")),"DECAM_RECEIPT_INSTALL_INSPECTION_REQUIRED")
        readers=[]
        for service,_,commissioning in roles.values():
            scm=tools["load"](tools["SCM"])
            scm["NAME"]=service
            reader=stack.enter_context(scm["opened"]())
            readers.append((service,scm,reader,commissioning))

        def verify_services():
            fence()
            for name,scm,reader,commissioning in readers:
                activation["need"](activation["ready"](ops["snapshot"](scm,reader),name,commissioning),
                                   "DECAM_RECEIPT_ADMIN_SERVICE_BASELINE")

        def verify_admin(tree):
            with ship["retained"](tree/"admin") as (handle,confirm):
                tools["verify_acl"](handle,admin_acl,access)
                for leaf,raw in admin_sources.items():
                    api["checked"](tree/"admin"/leaf,api["digest"](raw))
                confirm()
            measured=activation["commissioning_index"](tree)
            api["checked"](tree/"commissioning-index.json",api["digest"](measured))
            verify_services()

        def stage_admin(tree):
            verify_services()
            tools["create"](tree/"admin",admin_acl,access)
            for leaf,raw in admin_sources.items():
                tools["write_once"](tree/"admin"/leaf,raw)
            tools["write_once"](tree/"commissioning-index.json",activation["commissioning_index"](tree))
            verify_admin(tree)

        verify_services()
        installed=api["stage"](parent,manifest,archive,owner=owner,verify_fixture=stage_admin)
        verify_admin(installed)
        live=load(installed/"admin/avvia.py",ACTIVATOR_PIN)
        live["runtime"](installed)
    return {"runtimeFiles":86,"administrativeFiles":len(admin_sources),"activation":str(installed/"admin/avvia.py"),
            "commissioningIndexSha256":api["digest"](activation["commissioning_index"](installed)),
            "servicesVerifiedStopped":len(readers),"serviceStarted":False,"admissionRequested":False}


if __name__=="__main__":
    try:
        activation=load(ROOT/"avvia.py",ACTIVATOR_PIN)
        activation["need"](len(sys.argv)==1 and socket.gethostname().casefold()=="dsg-shared" and
                           ct.windll.shell32.IsUserAnAdmin() and Path(sys.executable)==activation["PYTHON"],
                           "DECAM_RECEIPT_ADMIN_INSTALL_CONTEXT")
        activation["read"](activation["PYTHON"],activation["PYTHON_PIN"])
        print(json.dumps(install(activation["INSTALL"].parent,activation["OWNER"]),sort_keys=True))
    except (OSError,ValueError,TypeError,KeyError) as error:
        label=str(error)
        print(label if label.startswith("DECAM_") else "DECAM_RECEIPT_ADMIN_INSTALL_FAILED",file=sys.stderr)
        raise SystemExit(13)
