"""Materialize the pinned scientific plan and hold its inputs before native dispatch."""
from contextlib import contextmanager
from hashlib import sha256
import json
from pathlib import Path

from conferma import require,wire
from custodia import PreparedHandoff,ENTRY_SHA256,write_once
from custodia_ingressi import HeldInputs
from fonte_r4 import identity
from padre_scientifico import ScientificParent
from risolvi_piano import STATIC,GEOMETRY,MATERIAL,FILTER_FRAGMENT,resolve

HERE=Path(__file__).parent
ASTRONOMY=Path("U:/coordinatore-r4-bkl046")


def read_pinned(path,pin):
    raw=path.read_bytes()
    require(sha256(raw).hexdigest()==pin,"ZTF_PARENT_SETUP_PIN:"+path.name)
    return raw


def plan_material():
    return (read_pinned(HERE/"piano-statico.json",STATIC),read_pinned(HERE/"geometria-coni.json",GEOMETRY),
            read_pinned(HERE/"launcherInputs.json",MATERIAL))


def input_rows(root,static,material,fragment):
    require(type(fragment) is bytes and 0<len(fragment)<=1024*1024 and
            sha256(fragment).hexdigest()==FILTER_FRAGMENT,"ZTF_PARENT_SETUP_FRAGMENT")
    static=json.loads(static)
    material=json.loads(material)
    rows=[dict(path=static["fields"][field]["inputFits"],bytes=static["fields"][field]["reference"]["input"]["byteLength"],
                sha256=static["fields"][field]["inputFitsSha256"]) for field in ("Orion","M20")]
    rows.append(dict(path=(root/"ztf-fragment.xspd").as_posix(),bytes=len(fragment),sha256=FILTER_FRAGMENT))
    for group,directory,files in (("Gaia","Gaia-DR3-SP-PixInsight-small-1.0.0",material["gaia"]),
                                   ("MARS","MARS-DR2-download",[material["mars"]])):
        for item in files:
            require(Path(item["name"]).name==item["name"],"ZTF_PARENT_SETUP_INPUT_LEAF:"+group)
            rows.append(dict(path=(ASTRONOMY/directory/item["name"]).as_posix(),bytes=item["bytes"],sha256=item["sha256"]))
    return tuple(rows)


@contextmanager
def prepare_scientific_parent(*,work,authority,binding,verify_binding,fragment,api,safe_path,lock_files,
                              profile_directory,seconds,science_runtime):
    """Expose the exact constructed parent while it owns the pinned inputs."""
    root=Path(work)
    admitted=authority.read()
    require(root.is_absolute() and root.drive=="O:" and safe_path(root)==root and
            root.name==admitted["reservation"] and binding["workRoot"]==root.as_posix() and
            callable(verify_binding) and 0<seconds<=3600,"ZTF_PARENT_SETUP_SCOPE")
    root_pin=identity(root,directory=True)
    frozen=wire(binding)
    require(verify_binding(json.loads(frozen)) is True,"ZTF_PARENT_SETUP_BINDING")
    static,geometry,material=plan_material()
    rows=input_rows(root,static,material,fragment)

    def verify_storage(directory,old):
        return directory==root and identity(root,directory=True)==old==root_pin

    def live():
        return authority.read()==admitted and verify_storage(root,root_pin)

    require(live(),"ZTF_PARENT_SETUP_ADMISSION")
    write_once(root/"ztf-fragment.xspd",fragment)
    held=HeldInputs(rows,safe_path=safe_path,api=api,live=live)
    custody=science=None

    def resolve_plan(value):
        return resolve(static,geometry,material,admitted=admitted,run_binding=value,
            verify_signed_launch=lambda row:wire(row)==frozen and verify_binding(row) is True,
            verify_paths=lambda directory,inputs,outputs:directory==root.as_posix() and
                len(inputs)==len(rows) and all(held.check_matching(row["path"],row["sha256"]) for row in inputs) and
                all(Path(path).parent==root and not (Path(path).exists() or Path(path).is_symlink()) for path in outputs))

    try:
        held.acquire()
        custody=PreparedHandoff(admitted=admitted,signed_binding=json.loads(frozen),
            pjsr=read_pinned(HERE/"candidata-pjsr.js",ENTRY_SHA256),resolve=resolve_plan,
            safe_path=safe_path,lock_files=lock_files,assert_live=live,verify_storage=verify_storage)
        plan=json.loads((root/"piano-risolto.json").read_bytes())
        science=ScientificParent(profile_directory=profile_directory,plan=plan,custody=custody,
            inputs=held,admitted=admitted,read_live=authority.read,api=api,safe_path=safe_path,
            lock_files=lock_files,seconds=seconds,**science_runtime)
        yield science,plan,held,custody
    finally:
        if science is None or science.native_launch is None or science.native_launch._state=="PREPARED":
            if science is not None and science.native_launch is not None:
                science.native_launch.abandon_before_launch()
            if custody is not None:
                custody.abandon_before_launch()
            if held._state in {"NEW","HELD"}:
                held.abandon_before_launch()

def run_parent_from_handoff(stream,reply,*,state,work_base,layout_raw,layout_sha256,request,nonce,fragment,api,safe_path,
                            lock_files,profile_directory,science_runtime,server,bridge,configuration,
                            node,title,window_class,run_seconds,close_seconds):
    """The registered parent reports a result only after the controlled native exit."""
    from consegna_piano import read_delivered_plan
    from ingresso_padre import bind_parent_handoff
    from tentativo import execute_with_signer

    with bind_parent_handoff(stream,state=state,work_base=work_base) as (authority,admitted,work,claim):
        binding,verify_binding,configured=read_delivered_plan(work=work,authority=authority,claim=claim,
            configuration=configuration,layout_raw=layout_raw,layout_sha256=layout_sha256,request=request,nonce=nonce)
        with prepare_scientific_parent(work=work,authority=authority,binding=binding,verify_binding=verify_binding,
                fragment=fragment,api=api,safe_path=safe_path,lock_files=lock_files,
                profile_directory=profile_directory,seconds=run_seconds,science_runtime=science_runtime) as prepared:
            science,plan,_,_=prepared
            result=execute_with_signer(science,authority,admitted,claim,work=work,server=server,bridge=bridge,
                configuration=configured,node=node,invocation=plan["fields"]["M20"]["invocation"],
                title=title,window_class=window_class,seconds=close_seconds)
        require(type(result) is dict and result.get("originalExitVerified") is True,"ZTF_PARENT_SETUP_RESULT")
        raw=wire(result)+b"\n"
        require(reply.write(raw)==len(raw),"ZTF_PARENT_SETUP_REPLY")
        reply.flush()
        return dict(result)
