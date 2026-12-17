"""Verify composition imports and concrete preflight boundaries without admission."""

import ctypes
from ctypes import wintypes
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
from shutil import disk_usage
import sys
from tempfile import TemporaryDirectory
from types import ModuleType
from uuid import uuid4


HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
GROUPS={
    "BKL046-MARS-DECam-Scadenze-Native-20261209":("padre","pipe_locale","trasporto","server","pubblica","budget",
                                             "profilo_padre","profilo_negoziazione"),
    "BKL046-MARS-DECam-Padre-Terminale-Differenziale-20261209":("artefatti","terminale"),
    "BKL046-MARS-DECam-Custodia-Differenziale-20261209":("custodia","verifica_xisf"),
    "BKL046-MARS-DECam-Terminale-Differenziale-20261209":("chiusura","finestra"),
    "BKL046-MARS-DECam-Canale-Differenziale-20261209":("autorita_padre",),
    "BKL046-MARS-DECam-Avvio-Profilo-R4-20261209":("avvio",),
    "BKL046-MARS-DECam-Processo-Originale-20261209":("processo",),
    "BKL046-MARS-DECam-Osservatore-Differenziale-20261209":("osserva",),
    "BKL046-MARS-DECam-Profilo-Nativo-Differenziale-20261209":("render",),
    "BKL046-MARS-DECam-Callback-Differenziale-20261209":("verifica_prodotto",),
    "BKL046-MARS-DECam-Custodia-Profilo-Differenziale-20261209":(("custodia","custodia_materiali"),),
    "BKL046-MARS-DECam-profilo-XSPD-20261203":("verifica",),
}


def digest(raw):
    return sha256(raw).hexdigest()


def load(name, file):
    raw=file.read_bytes()
    value=ModuleType(name)
    value.__file__=str(file)
    sys.modules[name]=value
    exec(compile(raw,str(file),"exec"),value.__dict__)
    return value


def refuse(action, reason):
    try:
        action()
    except ValueError as exc:
        assert str(exc)==reason,exc
    else:
        raise AssertionError(f"Expected refusal: {reason}")


def main(output, vendor):
    sys.path[:0]=[str(HERE),str(vendor.resolve(strict=True)),str(ROOT/"BKL046-riscontro-storage-20261202/runtime-decam-v476")]
    sources={}
    # Resolve aliases explicitly so two unrelated custody modules cannot be interchanged.
    for folder,files in GROUPS.items():
        sys.path.append(str(ROOT/folder))
        for item in files:
            source,name=(item,item) if type(item) is str else item
            file=ROOT/folder/(source+".py")
            sources[name]={"source":file.relative_to(ROOT).as_posix(),"sha256":digest(file.read_bytes())}
            if source!=name:
                load(name,file)
    from tentativo import AdmittedNativeAttempt, BUDGET_SHA
    from avvio import FRAGMENT_SHA, PROFILE_CONTRACT_SHA
    from budget import load_budget
    from osserva import ROOT as R4_ROOT, installed_material
    from profilo import ProfileCustody
    from render import K_ARCHIVE, PLAN_SHA
    from storage import AttemptStorage
    from tools.scientific_transients.local_registry import safe_path
    from tools.scientific_transients.native_read_locks import NativeReadLocks, _WindowsFiles

    installed=installed_material()
    active=R4_ROOT/"state/active.json"
    assert not active.exists()
    native_process=AdmittedNativeAttempt(source=BytesIO(),sink=BytesIO(),package=HERE,
                       paths={},safe_path=safe_path,file_api=_WindowsFiles())
    arguments=dict(scope={"operation":"other"},ack={},grant={},guardian_pid=0,nonce="",reviewed_ui={},invocations={})
    refuse(lambda:native_process.run(**arguments),"DECAM_NATIVE_PARENT_ORIGINAL")
    refuse(lambda:native_process.run(**arguments),"DECAM_NATIVE_PARENT_NO_RETRY")

    raw=(ROOT/"BKL046-MARS-DECam-Scadenze-Native-20261209/budget.json").read_bytes()
    limits=load_budget(raw,BUDGET_SHA,PLAN_SHA)
    assert (limits.profile,limits.spfc,limits.mgc,limits.overall)==(60,120,240,1200)
    refuse(lambda:load_budget(raw+b" ",BUDGET_SHA,PLAN_SHA),"DECAM_NATIVE_TIME_BUDGET_PIN")

    contract=ROOT/"BKL046-MARS-DECam-Custodia-Profilo-Differenziale-20261209/contratto-profilo.json"
    assert digest(contract.read_bytes())==PROFILE_CONTRACT_SHA
    prefs=ProfileCustody(contract,ordinary=Path(os.environ["APPDATA"])/"Pleiades",
                         open_locks=NativeReadLocks,observe=lambda:True)
    prefs.acquire()
    assert prefs.check_exit_integrity()
    prefs.release(lambda:True)
    assert digest((ROOT/"BKL046-MARS-DECam-profilo-Gaia-XSPD-20261203/decam-fragment.xspd").read_bytes())==FRAGMENT_SHA

    run=str(uuid4())
    scratch=K_ARCHIVE/"decam-scratch"/run
    with TemporaryDirectory(prefix="decam-native-preflight-",dir="O:/") as folder:
        directory=Path(folder)/run
        directory.mkdir()
        scratch.mkdir()
        try:
            storage=AttemptStorage(directory,scratch,reservation=run,safe_path=safe_path)
            assert storage.before_launch(directory,scratch)
            refuse(lambda:storage.check(directory,directory),"DECAM_NATIVE_STORAGE_DRIFT")
            space={"workBytes":disk_usage(directory).free,"physicalScratchBytes":disk_usage(scratch).free}
        finally:
            scratch.rmdir()
    kernel=ctypes.WinDLL("kernel32",use_last_error=True)
    session=wintypes.DWORD()
    assert kernel.ProcessIdToSessionId(os.getpid(),ctypes.byref(session)) and session.value>0
    assert not active.exists()
    report=dict(imports=len(sources),sourceFiles=sources,storage=space,preferencesVerified=True,
                coordinatorFilesVerified=len(installed),session=session.value,foreignOperationRefused=True,
                admissionRequested=False,pixInsightStarted=False)
    with output.open("x",encoding="ascii") as out:
        json.dump(report,out,sort_keys=True,indent=2)
        out.write("\n")


if __name__=="__main__":
    main(Path(sys.argv[1]),Path(sys.argv[2]))
