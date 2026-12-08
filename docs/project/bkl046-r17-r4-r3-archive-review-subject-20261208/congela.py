"""Freeze the Python and Node closure against one assembled common coordinator."""
import ast
from hashlib import sha256
import json
from pathlib import Path
import sys

BASE=Path("O:/dsg-shared-runtime-v3/calibration-api-probe-integration-20261117-r1")
BEFORE=BASE/"vm-dsg-shared-candidata-python-custodia-r18-20261208"
AFTER=BASE/"vm-dsg-shared-api-probe-r18-r3-permesso-archivio-20261208"
COMMON="K:/DigitalStarGate/pixinsight-coordination-20261114-r1/"
LAUNCHER=Path("O:/BKL046-API-probe-R4-Soggetto-Comune-R18-R2-20261208/prova-launcher")
PYTHON=Path("C:/Program Files/DSG-MARS-v12-Signer/python/python.exe")
PYTHON_SHA="c42d93504af87179011bdf7cbd81a1fd1e834ce8df36e49e34f12148e32c368d"
PINS={
    "fc12570cd8699e707a83ef12629399c3":"487681b0ea9e84aa4cb6ba0ad51338141cb2e3fa4068cf3e267fc9b1e32c717f",
    "b169697263b98e8d9e698d3d957cc1bc":"fab8fa8aee64ce7054b3322bb5cc48c2b2dd3b4c028806910efdc3383e2cff91",
}
JS={
    "coordinator_authority.cjs":"f0089a12f7e4ac455bc7d55032f9bce21a02e9bf71509fb2ce361b943fb97e0c",
    "persistent_launcher.cjs":"5155c4ced9ec98b0a1edc0a601f05ecfa259d0e313215e5fdf6860f16be4b106",
    "probe_common_owner_r3.cjs":"2e45627eaa6aed8bdba97fd9e01c75099a933d10307040432fb983ab7b2a5167",
    "probe_root_operator_r3.cjs":"2a2b0837c9f68e4d79e98c37c81975838d496f0a401a4b301f89fa6cc5d18065",
    "protected_entry.cjs":"7e9c89171effaf6c5c84301778bba20f512b9c6e60683f6a23ce6466dfa54d42",
    "review_authority.cjs":"41b12ae96d94c8cbfd5cd8cdf090f2ddf1612e43e706ea609b38f9bc70ef059e",
    "reviewed_probe_package.cjs":"384feb0c67de841f4ab96edc527d95bb7addec7b69e48dd9f4513fb599a12dfd",
}
COMMON_NAMES=("CURRENT.json","MANIFEST-R4.json","ARB-R4.md","RQ-R4.md","coordinator.py","original-parent-adapter.cjs")
HANDOFF_SHA="10cc03625aae25ef9cd02f05a64bbab128a1977308bf4cfdee37642b33503049"
PKG="project/tools/scientific_transients/"
OVERLAY=Path(__file__).resolve().parent/"innesto"
OVERLAY_PINS={
    'probe_entry.py': 'a36e6b46ca19f3dae018052b39f9a5b3e108905d8e1537623077dd0e6c6ec1e8',
    'probe_parent_factory.py': '0d239296ffc2ad16124d3cf3d9b8cca2ee1f4ffedeb423045bfaf0dea6cc3113',
    'probe_providers.py': '0b2c2076db161ac38fc3d29e1667bbcd087331d82c15d2d78f402cc4a1ebafbf',
    'probe_runtime_bridge.py': '0355bd0c73a9dc390d119e00bec2f443c2f43858168b5b1689b07b7926ae5cd9',
    'probe_transport.py': '195b9ee25ccbf296ddbbf341759c9fd441fd6d92a05e70eb199690d83ff8c78f',
    'release_custody.py': '0311a329c2799f9fe48e9eb7b1a694c6f56997a9a9c8ab2c7d28ff9eed3d5bbf',
}


def digest(raw):
    return sha256(raw).hexdigest()


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def check(path, sha, length=None):
    raw=Path(path).read_bytes()
    need(digest(raw)==sha and (length is None or length==len(raw)),str(path))
    return raw


def encode(value):
    return (json.dumps(value,ensure_ascii=True,indent=2)+"\n").encode("ascii")


def move(value):
    for sep in ("/","\\\\","\\"):
        value=value.replace(BEFORE.as_posix().replace("/",sep),AFTER.as_posix().replace("/",sep))
    return value


def compose(common_stage,output):
    need(Path(sys.executable)==PYTHON,"WRONG_RUNTIME")
    check(PYTHON,PYTHON_SHA)
    expected=set(COMMON_NAMES)|{"handoff.cjs"}
    need({p.name for p in common_stage.iterdir() if p.is_file()}==expected,"ASSEMBLED_COMMON_FILE_SET")
    common={name:(common_stage/name).read_bytes() for name in expected}
    need(digest(common["handoff.cjs"])==HANDOFF_SHA,"HANDOFF_PIN")
    current=json.loads(common["CURRENT.json"])
    need(current["state"]=="COMMON_POLICY_REQUIRES_QUALIFIED_BINDINGS"
         and current["manifestSha256"]==digest(common["MANIFEST-R4.json"])
         and current["reviewedGuardianSha256"]==digest(common["coordinator.py"]),"ASSEMBLED_CURRENT")
    for name in ("ARB-R4.md","RQ-R4.md"):
        need(current["reviews"][name]["result"]=="APPROVED" and
             current["reviews"][name]["sha256"]==digest(common[name]),"COMMON_REVIEW_INDEX")

    descriptors=[json.loads(check(BEFORE/f"candidate-descriptor-{operation}.json",sha))
                 for operation,sha in PINS.items()]
    first,second=descriptors
    need(first["rows"]==second["rows"] and first["invocation"]==second["invocation"],"DIVERGENT_INPUT")
    checked={row["path"]:check(row["path"],row["sha256"],row["byteLength"]) for row in first["rows"]}
    prefix=BEFORE.as_posix()+"/"
    original={path[len(prefix):]:raw for path,raw in checked.items() if path.startswith(prefix)}
    content={name:move(raw.decode("utf-8")).encode("utf-8") for name,raw in original.items()}
    need({p.name for p in OVERLAY.iterdir() if p.is_file()}==set(OVERLAY_PINS),"EXACT_OVERLAY")
    for name,sha in OVERLAY_PINS.items():
        need(PKG+name in content,"ORIGINAL_MODULE_REQUIRED")
        content[PKG+name]=check(OVERLAY/name,sha)
    for name,sha in JS.items():
        content[name]=check(LAUNCHER/name,sha)
    content["probe_common_owner_r3.cjs"]=check(OVERLAY.parent/"probe_common_owner_r3.cjs","dee465da6c7ab167d364f68f4cac5f5280eedad038b0d9190921b8f5c283aacb")
    content["coordinator_authority.cjs"]=check(OVERLAY.parent/"coordinator_authority.cjs","3a90c40117d16b05d8ce0673917f54b3688803dcca64a0c1c8c000f275b82ef7")
    content["probe_root_package_r4.cjs"]=content["reviewed_probe_package.cjs"]
    content["handoff.cjs"]=common["handoff.cjs"]

    def pin(path,raw):
        return dict(path=path,sha256=digest(raw),byteLength=len(raw))

    def row(old):
        path=old["path"]
        if path.startswith(COMMON):
            raw=common[path.removeprefix(COMMON)]
        elif path.startswith(prefix):
            raw=content[path.removeprefix(prefix)]
        else:
            raw=check(path,old["sha256"],old["byteLength"])
        return dict(old,**pin(move(path),raw))

    preflight=json.loads(original["PREFLIGHT-PINS.json"])
    for name in ("current","pythonImage","nativeImage","rootPackage"):
        preflight[name]=row(preflight[name])
    preflight["originalCommonCodeRows"]=[row(item) for item in preflight["originalCommonCodeRows"]]
    content["PREFLIGHT-PINS.json"]=encode(preflight)

    embedded=PKG+"probe_runtime_pins.py"
    source=original[embedded].decode("utf-8")
    assignments=[item for item in ast.parse(source).body
                 if isinstance(item,ast.Assign) and [getattr(t,"id",None) for t in item.targets]==["_DATA"]]
    need(len(assignments)==1,"RUNTIME_PIN_FORMAT")
    data=json.loads(ast.literal_eval(assignments[0].value.args[0]))
    for key,value in data.items():
        data[key]=[row(item) for item in value] if isinstance(value,list) else row(value)
    lines=source.splitlines(keepends=True)
    lines[assignments[0].lineno-1]="_DATA=json.loads("+repr(json.dumps(data,ensure_ascii=True,separators=(",",":")))+")\n"
    content[embedded]="".join(lines).encode("utf-8")

    manifest=json.loads(original["SOURCES-MANIFEST.json"])
    manifest["root"]=move(manifest["root"])
    for module in manifest["modules"]:
        raw=content["project/"+module["path"]]
        module.update(sha256=digest(raw),byteLength=len(raw))
    content["SOURCES-MANIFEST.json"]=encode(manifest)
    implementation=digest(content["SOURCES-MANIFEST.json"])
    bootstrap=json.loads(original["BOOTSTRAP-MANIFEST.json"])
    bootstrap.update(sourcesManifestPath=move(bootstrap["sourcesManifestPath"]),sourcesManifestSha256=implementation)
    content["BOOTSTRAP-MANIFEST.json"]=encode(bootstrap)

    rows=[row(item) for item in first["rows"]]
    for name in sorted(set(content)-set(original)):
        rows.append(pin((AFTER/name).as_posix(),content[name]))
    roots=[]
    for old in descriptors:
        previous=old["scope"]["operationRef"]
        scope=dict(old["scope"],operationRef=digest(("r18-r2-effects-consolidated:"+previous+implementation).encode())[:32],
                   sessionNonce=digest(("r18-r2-effects-consolidated:"+old["scope"]["sessionNonce"]+implementation).encode())[:32],
                   implementationSha256=implementation)
        args=old["invocation"]["argv"][:]
        args[7]=move(args[7])
        args[8]=digest(content["BOOTSTRAP-MANIFEST.json"])
        desc=dict(old,rows=rows,scope=scope,implementationSha256=implementation,
                  modules={role:move(path) for role,path in old["modules"].items()},
                  plan=row(old["plan"]),storageCode=row(old["storageCode"]),
                  storageContract=row(old["storageContract"]),invocation=dict(old["invocation"],argv=args))
        need(desc["plan"]["sha256"]==old["plan"]["sha256"],"SCIENTIFIC_PLAN_CHANGED")
        name=f"candidate-descriptor-{scope['operationRef']}.json"
        content[name]=encode(desc)
        roots.append(dict(operation=scope["operationRef"],descriptorSha256=digest(content[name])))
    for name,raw in content.items():
        if name.endswith(".py"):
            ast.parse(raw,filename=name)
    output.mkdir()
    for name,raw in content.items():
        path=output/name
        path.parent.mkdir(parents=True,exist_ok=True)
        with path.open("xb") as file:
            file.write(raw)
    need({r["path"]:check(r["path"],r["sha256"],r["byteLength"]) for r in first["rows"]}==checked,"BASELINE_CHANGED")
    return dict(schema="BKL046_R18_R2_EFFECTS_PERMIT_CONSOLIDATED_V1",logicalRoot=AFTER.as_posix(),files=len(content),
                descriptorRows=len(rows),pythonModules=len(manifest["modules"]),descriptors=roots,
                currentSha256=digest(common["CURRENT.json"]),installationPerformed=False,
                canonicalRegistryAccesses=0,nativeAdmissionRequested=False,pixInsightStarted=False)


if __name__=="__main__":
    print(json.dumps(compose(Path(sys.argv[1]),Path(sys.argv[2])),sort_keys=True,indent=2))
