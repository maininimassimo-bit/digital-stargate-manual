"""Freeze the Python and Node closure against one assembled common coordinator."""
import ast
from hashlib import sha256
import json
from pathlib import Path
import sys

BASE=Path("O:/dsg-shared-runtime-v3/calibration-api-probe-integration-20261117-r1")
BEFORE=BASE/"vm-dsg-shared-candidata-python-custodia-r18-20261208"
AFTER=BASE/"vm-dsg-shared-api-probe-r18-r11-observer-monotonic-fixture-20261208"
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
    "probe_common_owner_r3.cjs":"2e45627eaa6aed8bdba97fd9e01c75099a933d10307040432fb983ab7b2a5167",
    "probe_root_operator_r3.cjs":"2a2b0837c9f68e4d79e98c37c81975838d496f0a401a4b301f89fa6cc5d18065",
    "protected_entry.cjs":"7e9c89171effaf6c5c84301778bba20f512b9c6e60683f6a23ce6466dfa54d42",
    "review_authority.cjs":"41b12ae96d94c8cbfd5cd8cdf090f2ddf1612e43e706ea609b38f9bc70ef059e",
}
COMMON_NAMES=("CURRENT.json","MANIFEST-R4.json","ARB-R4.md","RQ-R4.md","coordinator.py","original-parent-adapter.cjs")
HANDOFF_SHA="9ca41ca813fee7a3fad9d298c34f4e0ca862b0621a4d9d5388ede0a4e826cd47"
PKG="project/tools/scientific_transients/"
OVERLAY=Path(__file__).resolve().parent/"innesto"
OVERLAY_PINS = {
    "launch_custody.py": "5152a14627c8bdab531ed353e3dce42b28a922bf21912441ae3e6b6fbf5dd8af",
    "parent_handoff.py": "18dc4c6af556ce9e21365760296c3900d0ce5f6a3f44d15142dbf95426be5558",
    "primitive_binding.py": "c67cc0285dddd19c6acad5202db6fb7365c854e22ccdbe10641a3bacb2be0626",
    "probe_entry.py": "a36e6b46ca19f3dae018052b39f9a5b3e108905d8e1537623077dd0e6c6ec1e8",
    "probe_original_exit.py": "d821ae70351bcaef3518e7ecb37f5ccca92307d4154e0e144a951a67feff55d6",
    "probe_parent_factory.py": "cb26adf9d824e48de16823efbde180cb8bed062385e3409bc6c6cdfe2ae29edc",
    "probe_parent_run.py": "8858865e3053f4aa4251f16d9909246d4cfecafc8a9d18eb0ee500197eca6b05",
    "probe_providers.py": "2319ecdfe8eec3abf67e7edcc7abdfb547f15af6bdaa4b69d0537355b04e90e2",
    "probe_runtime_bridge.py": "0355bd0c73a9dc390d119e00bec2f443c2f43858168b5b1689b07b7926ae5cd9",
    "probe_session.py": "5e7425bbfbbecc03179ca00cf09fbffc412d19eef37d47044abd53e2ae797e21",
    "probe_transport.py": "c24b95aa77333391d8c26eb5327c4f4105cde0d85e83283b80bce9887a567e44",
    "release_custody.py": "5fed8bfe8ea46375a8589ce8dd3f97bd8629fe20b34d1afe1bb7626e05d69506",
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
    content["probe_common_owner_r3.cjs"]=check(OVERLAY.parent/"probe_common_owner_r3.cjs","665226efcf13b0ac560f0bb4f863414d98c2e5a95c92b4dbef42193d20e058cf")
    content["probe_parent_channel_r2.cjs"]=check(OVERLAY.parent/"probe_parent_channel_r2.cjs","ba15a07848148750a8814f1bd0d00e7f23ae38e755e2b8555cbab5f4a8bb55cb")
    content["coordinator_authority.cjs"]=check(OVERLAY.parent/"coordinator_authority.cjs","325d7808faf82fa6f61a480bb4dc6a77392df4c696e8366f0d171e1e5e45b74f")
    content["persistent_launcher.cjs"]=check(OVERLAY.parent/"persistent_launcher.cjs","d05c052a793f6a8e0b6ef0cc3fb0adaeb6b529ce8bdf993032e2bd03cb1ceb85")
    content["reviewed_probe_package.cjs"]=check(OVERLAY.parent/"reviewed_probe_package.cjs","19d13254432f19a9b5e7522a223e532d9b4b9639fc403439e2d8320f26270dda")
    content["probe_root_package_r4.cjs"]=content["reviewed_probe_package.cjs"]
    content["handoff.cjs"]=common["handoff.cjs"]

    content["project/OPERATION-PLAN.txt"]=check(OVERLAY.parent/"PIANO-PROPOSTO.txt","315a9ad41e61088e9f4070115131019bba5cdb27b341eff51474f40bdc0664f1")

    def pin(path,raw):
        return dict(path=path,sha256=digest(raw),byteLength=len(raw))

    channel_source=first["modules"]["channel"]
    channel_name="probe_parent_channel_r2.cjs"
    need(channel_source==(BASE/channel_name).as_posix() and
         sum(item["path"]==channel_source for item in first["rows"])==1,"ORIGINAL_CHANNEL_PIN")
    channel_target=(AFTER/channel_name).as_posix()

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
        scope=dict(old["scope"],operationRef=digest(("r18-r11-observer-monotonic:"+previous+implementation).encode())[:32],
                   sessionNonce=digest(("r18-r11-observer-monotonic:"+old["scope"]["sessionNonce"]+implementation).encode())[:32],
                   implementationSha256=implementation,planSha256="315a9ad41e61088e9f4070115131019bba5cdb27b341eff51474f40bdc0664f1")
        args=old["invocation"]["argv"][:]
        args[7]=move(args[7])
        args[8]=digest(content["BOOTSTRAP-MANIFEST.json"])
        desc=dict(old,rows=rows,scope=scope,implementationSha256=implementation,
                  modules={role:channel_target if role=="channel" else move(path)
                           for role,path in old["modules"].items()},
                  plan=row(old["plan"]),storageCode=row(old["storageCode"]),
                  storageContract=row(old["storageContract"]),invocation=dict(old["invocation"],argv=args))
        need(sum(item["path"]==desc["modules"]["channel"] and
                 item["sha256"]==digest(content[channel_name]) for item in rows)==1,
             "COMPOSED_CHANNEL_PIN")
        need(desc["plan"]["sha256"]==scope["planSha256"] and old["plan"]["sha256"]!=scope["planSha256"],"REVIEWED_PLAN_REVISION_REQUIRED")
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
    return dict(schema="BKL046_R18_R11_OBSERVER_MONOTONIC_CONSOLIDATED_V1",logicalRoot=AFTER.as_posix(),files=len(content),
                descriptorRows=len(rows),pythonModules=len(manifest["modules"]),descriptors=roots,
                currentSha256=digest(common["CURRENT.json"]),installationPerformed=False,
                canonicalRegistryAccesses=0,nativeAdmissionRequested=False,pixInsightStarted=False)


if __name__=="__main__":
    print(json.dumps(compose(Path(sys.argv[1]),Path(sys.argv[2])),sort_keys=True,indent=2))
