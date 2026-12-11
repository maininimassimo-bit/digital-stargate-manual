"""Production-only IGAPS parent entry. The reviewed launcher pins its policy and this file."""
from hashlib import sha256
from importlib.abc import Loader,MetaPathFinder
from importlib.util import spec_from_loader
import json
import msvcrt
import os
from pathlib import Path
import re
import stat
import sys
from types import ModuleType

HERE=Path(__file__).resolve().parent
ROOT=Path("K:/DigitalStarGate/pixinsight-coordination-20261114-r1")
R4={
    "CURRENT.json":"da446f4272522fd192f6de3dab61fb63b22a0f4f8491772ae4475ca0cb2518dd",
    "MANIFEST-R4.json":"61d38f0160ba2650cea167e7e1a5fbe5af1d4b448ddc085f2f8845f36e7a4150",
    "coordinator.py":"d09aab4e9e1d20841503dbd6f4a520b7a2d4b738eeb06adecd339f7cf59b2335",
    "original-parent-adapter.cjs":"2fe08ef35c126f97b9fce3e382070acf21070ebe8c76fcf5519dc393024464a2",
}
PIXINSIGHT=Path("C:/Program Files/PixInsight/bin/PixInsight.exe")
PI_PIN="76d2339130b58be3d112b66cafc578d9f859d80c96842b2ba2dfbbdcdc8b2943"
HEX=re.compile("[a-f0-9]{64}")
MODULES={
    "parent_channel.py","native_parent.py","native_identity.py","owned_window.py","supervisor_ui.py",
    "terminal_console.py","terminal_contract.py","startup_intent.py","window_identity.py","window_actions.py",
    "capture_worker.py","owned_console.py","read-window-text.ps1",
    "archive_readback.py","lease_witness.py","collect_guardian_binding.py","guardian_binding.py","verify_parent_action.cjs",
}


def need(ok,code):
    if not ok:
        raise ValueError(code)


def unique(pairs):
    out={}
    for k,v in pairs:
        need(k not in out,"IGAPS_ENTRY_DUPLICATE_JSON_KEY")
        out[k]=v
    return out


def decode(raw):
    return json.loads(raw,object_pairs_hook=unique)


def checked(path,pin,limit):
    need(type(pin) is str and HEX.fullmatch(pin),"IGAPS_ENTRY_PIN_FORMAT")
    need(path.is_absolute() and path.resolve()==path,"IGAPS_ENTRY_CANONICAL_PATH")
    before=path.lstat()
    same=lambda x: all(getattr(x,k)==getattr(before,k) for k in
        ("st_dev","st_ino","st_size","st_mtime_ns","st_birthtime_ns","st_nlink"))
    need(stat.S_ISREG(before.st_mode) and not before.st_file_attributes&0x400
         and before.st_nlink==1 and 0<before.st_size<=limit,"IGAPS_ENTRY_FILE")
    with path.open("rb") as handle:
        need(same(os.fstat(handle.fileno())),"IGAPS_ENTRY_FILE_MOVED")
        raw=handle.read(limit+1)
        need(len(raw)==before.st_size and same(os.fstat(handle.fileno())),"IGAPS_ENTRY_FILE_CHANGED")
    need(same(path.lstat()) and sha256(raw).hexdigest()==pin,"IGAPS_ENTRY_COMPONENT_PIN")
    return raw


def preflight(policy_file,policy_pin):
    policy=decode(checked(policy_file,policy_pin,65536))
    need(policy["schema"]=="BKL046_IGAPS_PRODUCTION_PARENT_POLICY_V1" and
         policy["host"]==os.environ.get("COMPUTERNAME","").upper()=="DSG-SHARED",
         "IGAPS_ENTRY_HOST")
    need(policy["r4Root"]==str(ROOT) and policy["r4Pins"]==R4,
         "IGAPS_ENTRY_R4_POLICY")
    installed={name:checked(ROOT/name,pin,65536) for name,pin in R4.items()}
    current=decode(installed["CURRENT.json"])
    need(current["manifestSha256"]==R4["MANIFEST-R4.json"] and
         current["sharedState"]==str(ROOT/"state"),"IGAPS_ENTRY_R4_CURRENT")
    for path,pin in ((PIXINSIGHT,PI_PIN),(Path(sys.executable),policy["pythonSha256"]),
                      (Path(policy["node"]),policy["nodeSha256"])):
        checked(path,pin,256*1024*1024)
    subject=decode(checked(Path(policy["subjectFile"]),policy["subjectSha256"],131072))
    need(subject["scope"]=="BKL046_IGAPS_APERTURE_VM_LAUNCHER" and
         subject["operation"]=="BKL046_IGAPS_NATIVE_APERTURE_REPLAY_2003_001" and
         MODULES | {"parent_entry.py"} <= subject["memberSha256"].keys(),"IGAPS_ENTRY_SUBJECT_SCOPE")
    checked(HERE/"parent_entry.py",subject["memberSha256"]["parent_entry.py"],131072)
    components={name:checked(HERE/name,subject["memberSha256"][name],131072) for name in MODULES}
    trust=decode(checked(Path(policy["parentTrustFile"]),policy["parentTrustSha256"],8192))
    need(trust["schema"]=="BKL046_IGAPS_PARENT_CHANNEL_TRUST_V1" and
         trust["subjectSha256"]==policy["subjectSha256"] and
         re.fullmatch("[a-f0-9]{32}",trust["channelNonce"]),"IGAPS_ENTRY_TRUST_SCOPE")
    roots=[]
    for k in ("dispatchRoot","numericalRoot"):
        path=Path(policy[k])
        need(path.is_absolute() and path.is_relative_to(Path("O:/")) and
             path.resolve()==path and path.is_dir() and not path.lstat().st_file_attributes&0x400,
             "IGAPS_ENTRY_WORK_DIRECTORY")
        roots.append(path.resolve())
    dispatch,numerical=roots
    need(not dispatch.is_relative_to(numerical) and not numerical.is_relative_to(dispatch),
         "IGAPS_ENTRY_SHARING_WORK_ROOT")
    loader=PinnedModules(components)
    sys.meta_path.insert(0,loader)
    from archive_readback import PermanentReadback,valid_ids
    archive=PermanentReadback(policy["archiveRoots"],checked,decode)
    return policy,installed,components,archive,valid_ids


class PinnedModules(MetaPathFinder,Loader):
    def __init__(self,files):
        self.files=files
    def find_spec(self,fullname,path=None,target=None):
        return spec_from_loader(fullname,self) if fullname+".py" in self.files else None
    def create_module(self,spec):
        return None
    def exec_module(self,module):
        name=module.__name__+".py"
        module.__file__=str(HERE/name)
        exec(compile(self.files[name],module.__file__,"exec"),module.__dict__)


def capture_command(components):
    # The isolated worker imports the same verified bytes as its parent.
    names=("native_identity","window_identity","window_actions","capture_worker")
    sources=[(name,str(HERE/(name+".py")),components[name+".py"]) for name in names]
    code=(
        "import sys\n"
        "from types import ModuleType\n"
        "for name,path,raw in " + repr(sources) + ":\n"
        "    module=ModuleType(name)\n"
        "    module.__file__=path\n"
        "    sys.modules[name]=module\n"
        "    exec(compile(raw,path,'exec'),module.__dict__)\n"
        "module.main()\n"
    )
    from subprocess import list2cmdline
    command=[sys.executable,"-I","-B","-S","-c",code]
    need(len(list2cmdline(command))<30000,"IGAPS_ENTRY_CAPTURE_COMMAND_LENGTH")
    return command


def run(policy,installed,components,archive,valid_ids):
    sys.cfa_capture_command=capture_command(components)
    import collect_guardian_binding as collector
    from lease_witness import LeaseWitness
    from owned_window import creation,get_current_process
    from native_parent import NativeParent,pixinsight_child
    from parent_channel import action_reader,serve
    coordinator=ModuleType("canonical_pinned_coordinator")
    exec(compile(installed["coordinator.py"],str(ROOT/"coordinator.py"),"exec"),coordinator.__dict__)
    birth=creation(get_current_process())
    msvcrt.setmode(3,os.O_BINARY)
    with os.fdopen(3,"wb",buffering=0) as pipe:
        pipe.write(f"{os.getpid()} {birth}\n".encode("ascii"))

    def active(approved):
        need(approved["subjectSha256"]==policy["subjectSha256"] and
             approved["originalParent"]=={"pid":os.getpid(),"creationFiletime":birth},
             "IGAPS_ENTRY_ORIGINAL_PARENT")
        expected=dict(approved,pid=os.getpid(),creationFiletime=birth)
        return LeaseWitness(ROOT/"state",expected,collector,collector.ProcessObservers(coordinator.toolhelp))

    def console_parent(folder,binding,read_lease,allow):
        return NativeParent(folder,binding,read_lease,allow,pixinsight_child)

    read=action_reader(Path(policy["node"]),HERE/"verify_parent_action.cjs",policy["nodeSha256"],
        sha256(components["verify_parent_action.cjs"]).hexdigest(),Path(policy["parentTrustFile"]),
        policy["parentTrustSha256"])

    def read_seal(binding):
        from terminal_contract import SEAL_NAME,SEAL_LIMIT
        path=Path(policy["numericalRoot"])/binding["requestId"]/SEAL_NAME
        from startup_intent import read_exact
        return read_exact(path,SEAL_LIMIT)

    serve(sys.stdin.buffer.readline,lambda x:print(json.dumps(x,separators=(",",":")),flush=True),
        read,active,console_parent,Path(policy["dispatchRoot"]),read_seal=read_seal,
        verify_archive=archive,validate_ids=valid_ids)


if __name__=="__main__":
    mode,file,pin=sys.argv[1:]
    need(mode in ("inspect","serve"),"IGAPS_ENTRY_MODE")
    policy,installed,components,archive,valid_ids=preflight(Path(file),pin)
    if mode=="inspect":
        print(json.dumps(dict(host=policy["host"],subjectSha256=policy["subjectSha256"],
            verifiedMembers=len(components),canonicalR4ReadOnlyVerified=True,
            activeReservationQueried=False,pixInsightStarted=False)))
    else:
        run(policy,installed,components,archive,valid_ids)
