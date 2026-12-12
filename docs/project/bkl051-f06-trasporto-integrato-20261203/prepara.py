from hashlib import sha256
import ast
import json
from pathlib import Path
import sys

INTEGRATOR="dc3f19d99b14f3c2fb86403a51930c61845106332c60c434d32de912233a6be9"


def digest(raw):
    return sha256(raw).hexdigest()


def encode(value):
    return json.dumps(value,sort_keys=True,separators=(",",":"),allow_nan=False).encode("ascii")


def main(root,integrator,base,launcher,freezer,patches,node,trust):
    if (root/"candidate").exists() or root.drive.upper()!="O:" or not root.name.startswith("BKL051-F06-transport-fixture-"):
        raise ValueError("Invalid fixture boundary")
    raw=integrator.read_bytes()
    if digest(raw)!=INTEGRATOR:
        raise ValueError("Integrator differs from record")
    env={"__name__":"fixed_integrator","__file__":str(integrator)}
    exec(compile(raw,str(integrator),"exec"),env)
    target=root/"candidate"
    target.mkdir()
    env["main"](base,launcher,freezer,patches,target,node,trust,
                digest(trust.read_bytes()),digest(Path(sys.executable).read_bytes()),digest(node.read_bytes()))
    package=target/"package"
    entry=package/"tools/scientific_transients/_calibration_pair_operator_entry.py"
    source=entry.read_text("ascii")
    anchor="        authority=authority_factory_from_stream(stream,deployment=DEPLOYMENT)"
    if source.count(anchor)!=1:
        raise ValueError("Observer boundary differs")
    state=root/"synthetic-state"
    state.mkdir()
    observer=(
        "        from pathlib import Path\n"
        "        from .r4_parent_observer import _observe\n"
        "        from .collect_guardian_binding import coordinator_module\n"
        "        toolhelp = coordinator_module().toolhelp\n"
        "        authority = authority_factory_from_stream(stream, deployment=DEPLOYMENT,\n"
        "            read_live_factory=lambda **kw: lambda: _observe(Path("
        +repr(str(state))+"),toolhelp,**kw))"
    )
    source=source.replace(anchor,observer).encode("ascii")
    ast.parse(source)
    entry.write_bytes(source)
    index_path=package/"sources.json"
    members=json.loads(index_path.read_bytes())
    for module in members["modules"]:
        if module["path"]==entry.relative_to(package).as_posix():
            module.update(sha256=digest(source),byteLength=len(source))
    index_raw=encode(members)
    index_path.write_bytes(index_raw)
    manifest_path=package/"bootstrap-manifest.json"
    manifest=json.loads(manifest_path.read_bytes())
    manifest["sourcesManifestSha256"]=digest(index_raw)
    manifest_raw=encode(manifest)
    manifest_path.write_bytes(manifest_raw)
    bootstrap=package/"bootstrap.py"
    literal=next(ast.literal_eval(n.value) for n in ast.parse(bootstrap.read_bytes()).body
                 if isinstance(n,ast.Assign) and n.targets[0].id=="ENTRY")
    if digest(literal.encode("ascii"))!=manifest["entrySha256"]:
        raise ValueError("Bootstrap entry differs")
    binding=json.loads((target/"review-subject.json").read_bytes())
    binding["bootstrapBinding"].update(sourcesManifestSha256=digest(index_raw),
                                        bootstrapManifestSha256=digest(manifest_raw))
    spec=dict(python=sys.executable,argv=["-I","-S","-B","-c",literal,str(bootstrap),
                 manifest["bootstrapSha256"],str(manifest_path),digest(manifest_raw)],
              subjectSha256=digest(encode(binding)),moduleCount=len(members["modules"]))
    with (root/"fixture-invocation.json").open("xb") as stream:
        stream.write(encode(spec))


if __name__=="__main__":
    main(*(Path(x) for x in sys.argv[1:]))
