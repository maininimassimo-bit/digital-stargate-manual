"""Load only reviewed launcher members and dispatch the operator's Python services."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from types import ModuleType

R4_ROOT=Path("K:/DigitalStarGate/pixinsight-coordination-20261114-r1")
R4_COORDINATOR_PIN="d09aab4e9e1d20841503dbd6f4a520b7a2d4b738eeb06adecd339f7cf59b2335"
CORE=(("binding","runtime/binding.py"),("collector","runtime/collect_binding.py"),
      ("admission","runtime/ammissione.py"),("services","runtime/servizi.py"),("r4_release","runtime/r4_release.py"))
PARENT=(("native_identity","runtime/native_identity.py"),("parent_barrier","runtime/parent_barrier.py"),
        ("window_identity","runtime/window_identity.py"),("window_actions","runtime/window_actions.py"),
        ("weighted_native_memory_budget_h_v1","runtime/weighted_native_memory_budget_h_v1.py"),
        ("memory","runtime/native_stream_host_memory_preflight_h_v1.py"),("render","pjsr/render.py"),
        ("prepare","runtime/prepara.py"),("launcher","runtime/launcher.py"),("preboot","runtime/preboot.py"),
        ("supervisore","runtime/supervisore.py"),("rendezvous","runtime/rendezvous.py"),
        ("mailbox","runtime/mailbox.py"),("terminale","runtime/terminale.py"),
        ("terminale_console","runtime/terminale_console.py"),("sorveglia","runtime/sorveglia.py"),
        ("session","runtime/sessione.py"),("parent","runtime/padre.py"),("parent_host","runtime/parent_host.py"),
        ("provider","runtime/console_client.py"))


def need(ok,reason):
    if not ok:
        raise ValueError(reason)


def load_bytes(path,pin):
    need(path.resolve(strict=True)==path,"bootstrap redirected file")
    raw=path.read_bytes()
    need(sha256(raw).hexdigest()==pin,"bootstrap byte pin differs: "+path.name)
    return raw


def load(path,pin,name):
    raw=load_bytes(path,pin)
    module=ModuleType(name)
    module.__file__=str(path)
    sys.modules[name]=module
    exec(compile(raw,str(path),"exec"),module.__dict__)
    return module


def dispatch(mode,root,expected_subject,message):
    subject_file=root/"subject.json"
    subject=json.loads(load_bytes(subject_file,expected_subject))
    need(subject["schema"]=="BKL046_DRIZZLE_DEPLOYABLE_SUBJECT_V1" and
         subject["operation"]=="BKL046_DRIZZLE_LAYOUT_DSG_SHARED_001","bootstrap subject scope differs")
    if mode in {"parent","inspect-parent"}:
        names=CORE+PARENT
    else:
        need(mode in {"inspect","binding","exit","release"},"bootstrap mode differs")
        names=CORE
    files=subject["memberSha256"]
    # Validate the entire input set before importing any member.
    for name,path in names:
        load_bytes(root/path,files[path])
    modules={name:load(root/path,files[path],name) for name,path in names}
    modules["r4"]=load(R4_ROOT/"coordinator.py",R4_COORDINATOR_PIN,"r4")
    collector,admission,services=(modules[key] for key in ("collector","admission","services"))
    state=admission.installed_state(collector.read_stable)
    if mode in {"inspect","inspect-parent"}:
        return dict(subjectSha256=expected_subject,components=len(modules),canonicalDescriptorVerified=True,
                    canonicalRegistryOpened=False)
    directory=Path(message["directory"])
    need(directory.is_absolute() and directory.parent==Path("O:/") and
         directory.name.startswith("BKL046-Drizzle-pipe-smoke-"),"bootstrap run directory outside output volume")
    if mode=="exit":
        return services.verify_exit(directory,message["binding"],collector.read_stable,return_pin=True)
    if mode=="release":
        return services.verify_release(directory,state,message["binding"],message["releasePins"],message["exitPin"],
            collector.read_stable,modules["r4_release"].reconcile_released)
    policy=dict(message["policy"],subjectFile=str(subject_file),
                consoleWire=str(root/"runtime/console_wire.cjs"))
    need(policy["subjectSha256"]==expected_subject,"bootstrap policy subject differs")
    descriptor_pin=files["authority/layout-descriptor.json"]
    need(policy["descriptorSha256"]==descriptor_pin,"bootstrap policy descriptor differs")
    load_bytes(root/"authority/layout-descriptor.json",descriptor_pin)
    if mode=="binding":
        return services.collect_binding(message["ack"],message["guardianPid"],policy,state=state,
            watcher=collector.ProcessObservers(modules["r4"].toolhelp),
            read_records=collector.read_records,observe_bound=admission.observe_bound)
    return modules["parent_host"].run(directory,policy,modules=modules,node=Path(policy["node"]),
        verifier=root/"runtime/autorita.cjs",observe_console=modules["provider"].observer(policy,subject))


if __name__=="__main__":
    mode,root,expected,argument=sys.argv[1:]
    request=json.loads(argument)
    result=dispatch(mode,Path(root),expected,request)
    print(json.dumps(result,sort_keys=True),flush=True)
