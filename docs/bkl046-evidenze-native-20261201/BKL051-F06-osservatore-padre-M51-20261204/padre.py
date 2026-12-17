from hashlib import sha256
from pathlib import Path
import json
import os
import sys
import types


R4 = Path("K:/DigitalStarGate/pixinsight-coordination-20261114-r1")
R4_SHA = "d09aab4e9e1d20841503dbd6f4a520b7a2d4b738eeb06adecd339f7cf59b2335"
OP = "05664aa9514d4debb235d72284e00693"
OLD = "3711a439a3db4040b7eb7cfcf1cd19e0"
SUBJECT = "a37d298581f9b01742dbcd97e047b44cda43371f1f42ad5af86cd4ab966bf899"


def need(ok,message):
    if not ok:
        raise ValueError(message)


def digest(raw):
    return sha256(raw).hexdigest()


def installed():
    code = R4 / "coordinator.py"
    raw = code.read_bytes()
    need(digest(raw)==R4_SHA,"F06_PINNED_R4")
    module=types.ModuleType("f06_pinned_r4_fixture")
    module.__file__=str(code)
    sys.modules[module.__name__]=module
    exec(compile(raw,str(code),"exec"),module.__dict__)
    return module


def load(candidate):
    package=candidate/"package"
    subject_raw=(candidate/"review-subject.json").read_bytes()
    need(digest(subject_raw)==SUBJECT,"F06_ORIGINAL_PARENT_SUBJECT")
    binding=json.loads(subject_raw)["bootstrapBinding"]
    manifest=(package/"bootstrap-manifest.json").read_bytes()
    need(digest(manifest)==binding["bootstrapManifestSha256"],"F06_ORIGINAL_PARENT_BOOTSTRAP")
    index=(package/"sources.json").read_bytes()
    need(digest(index)==binding["sourcesManifestSha256"],"F06_ORIGINAL_PARENT_SOURCES")
    loader_path=package/"loader.py"
    loader=loader_path.read_bytes()
    need(digest(loader)==binding["loaderSha256"],"F06_ORIGINAL_PARENT_LOADER")
    module=types.ModuleType("f06_verified_original_sources")
    module.__file__=str(loader_path)
    exec(compile(loader,str(loader_path),"exec"),module.__dict__)
    return module.VerifiedSources(index,digest(index)).install()


def emit(row):
    print(json.dumps(row,separators=(",",":")),flush=True)


def parent(state,candidate):
    source=load(candidate)
    from tools.scientific_transients.handoff import read_handoff
    from tools.scientific_transients.r4_parent_observer import _observe,check_installation,ProcessObservers
    r4=installed()
    check_installation()
    observations=ProcessObservers(r4.toolhelp)
    with observations.open(os.getpid()) as handle:
        creation=observations.sample({os.getpid():handle})[os.getpid()]["creationFiletime"]
    emit(dict(pid=os.getpid(),creationFiletime=str(creation)))
    try:
        with os.fdopen(4,"rb") as stream:
            grant=read_handoff(stream)
        result=_observe(state,r4.toolhelp,reservation=grant["reservation"],guardian_pid=grant["guardianPid"],
                        active_sha256=grant["activeSha256"],original_sha256=grant["originalSha256"])
        need(source.assert_intact(),"F06_PARENT_SOURCE_DRIFT")
        emit(dict(status="OBSERVED",observation=result))
        return 0
    except Exception as error:
        emit(dict(status="REFUSED",reason=str(error)))
        return 5


def main():
    mode,state,args=sys.argv[1:]
    state=Path(state)
    need(state.drive=="O:" and state.name=="state-fixture"
         and state.parent.parent.name.startswith("f06-parent-observer-"),"F06_OBSERVER_PRIVATE_STATE")
    if mode=="guardian":
        need(args in (OP,OLD) and not state.exists(),"F06_OBSERVER_GUARDIAN_MODE")
        return installed().serve("BKL-051",args,state=state,scanner=lambda:[])
    need(mode=="parent","F06_OBSERVER_MODE")
    return parent(state,Path(args))


if __name__=="__main__":
    raise SystemExit(main())