"""Compose and pin the R18 Python bootstrap without changing R17 or the canonical gate."""
import ast
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT = Path(__file__).parent
WORK = Path("O:/dsg-shared-runtime-v3")
BASE = WORK / "calibration-api-probe-integration-20261117-r1"
R17 = BASE / "vm-dsg-shared-candidata-python-r17-20261207"
R18 = BASE / "vm-dsg-shared-candidata-python-custodia-r18-20261208"
HANDOFF = Path("O:/BKL046-API-probe-R4-Protocollo-Custodia-R18-20261208")
PYTHON = Path("C:/Program Files/DSG-MARS-v12-Signer/python/python.exe")
PYTHON_SHA = "c42d93504af87179011bdf7cbd81a1fd1e834ce8df36e49e34f12148e32c368d"
PINS = {
    "8cafd774c62849b2f9c3193f1f82c98b": "a1885284b7510e1811a30b5558b109d5e061ab01b7733d867ba933c744afb471",
    "82b3a29786968f86f95bbc2a6305ea30": "6f384f21cca02d8c41455662f919c28c8eb7e6f79867ce084a8003cfc5a5e9fd",
}
SUPPORT = {
    "release_custody.py": "4445af66551a9986cc6cf50af049b63519e9f2fdea2a7054b032e77e553750cd",
    "launch_custody.py": "2df6b003dbb269a4f37ea062892c2e210447f23f7f35aeF37a7613c9760583c4".lower(),
    "parent_handoff.py": "59172d4ee1ab7450864d53ce502c5d4e976a9fa0833731a0cab56413c378e79a",
}
PACKAGE = "project/tools/scientific_transients/"


def digest(raw):
    return sha256(raw).hexdigest()


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def read(path, pin, size=None):
    raw = Path(path).read_bytes()
    need(digest(raw) == pin and (size is None or size == len(raw)), str(path))
    return raw


def encode(value):
    return (json.dumps(value, ensure_ascii=True, indent=2) + "\n").encode("ascii")


def replace(text, old, new):
    need(text.count(old) == 1, "SOURCE_LAYOUT: " + old)
    return text.replace(old, new)


def move(text):
    before, after = R17.as_posix(), R18.as_posix()
    for sep in ("/", "\\\\", "\\"):
        text = text.replace(before.replace("/", sep), after.replace("/", sep))
    return text


def change(content, name, edits):
    raw = content[PACKAGE + name]
    text = raw.decode("utf-8").replace("\r\n","\n")
    for old,new in edits:
        text = replace(text,old,new)
    content[PACKAGE + name] = text.encode("utf-8")


def compose_parent(content):
    for name,pin in SUPPORT.items():
        content[PACKAGE + name] = read(HANDOFF / name, pin)

    change(content, "launch_custody.py", [
        ("from release_custody import WindowsFiles", "from .release_custody import WindowsFiles"),
        ("    def spawn_once(self, spawn_original, *args):",
         "    def spawn_original_once(self, spawn_original, *args):"),
        ("""            # If loss follows the precondition, preserve both the process object
            # and the duplicate lease through reconciliation. No automatic retry.
            self.require_live()
            return self.spawned""", "            return self.spawned"),
    ])
    launch = content[PACKAGE+"launch_custody.py"]
    content[PACKAGE+"launch_custody.py"] = launch + b"""
    def verify_after_capture(self, process):
        require(self.attempted and self.spawned is not None and self.spawned is process, "ORIGINAL_START_RESULT")
        self.require_live()
"""

    change(content, "parent_handoff.py", [
        ("from launch_custody import OriginalLaunchCustody", "from .launch_custody import OriginalLaunchCustody"),
        ("    return custody", "    return custody, (expected['operation'], expected['reservation'], expected['guardian'][0])"),
    ])
    change(content, "probe_parent_run.py", [
        ("from tools.scientific_transients import probe_parent_factory,probe_transport,probe_runtime_bridge",
         "from tools.scientific_transients import probe_parent_factory,probe_transport,probe_runtime_bridge,parent_handoff"),
        ("    factory=probe_parent_factory.VerifiedProbeFactory(bootstrap)",
         """    launch_custody, claim = parent_handoff.accept_and_confirm()
    bootstrap.assert_intact()
    factory=probe_parent_factory.VerifiedProbeFactory(bootstrap, launch_custody=launch_custody, launch_claim=claim)"""),
    ])
    change(content, "probe_parent_factory.py", [
        ("from tools.scientific_transients import native_verified_bootstrap as canonical",
         "from tools.scientific_transients import native_verified_bootstrap as canonical\nfrom tools.scientific_transients.launch_custody import OriginalLaunchCustody"),
        ("    def __init__(self,bootstrap):", "    def __init__(self,bootstrap,*,launch_custody,launch_claim):"),
        ("        self.bootstrap=bootstrap;", """        need(type(launch_custody) is OriginalLaunchCustody and type(launch_claim) is tuple and len(launch_claim)==3,'ORIGINAL_LAUNCH_CUSTODY_REQUIRED')
        self._launch_custody=launch_custody
        self._launch_claim=launch_claim
        self.bootstrap=bootstrap;"""),
        ("            res=active['reservation'];self.current_self=", """            need((active['operation'],active['reservation'],active.get('coordinatorPid'))==self._launch_claim,'OWN_ADMISSION_HANDOFF_CHANGED')
            self._launch_custody.require_live()
            res=active['reservation'];self.current_self="""),
        ("                self.ui.mark_launch_intent_once();return original_spawn(executable,entry,work)",
         """                self.ui.mark_launch_intent_once()
                return self._launch_custody.spawn_original_once(original_spawn,executable,entry,work)"""),
        ("components=dict(spawn_native=spawn,HeldNativeProcess=", 
         "components=dict(spawn_native=spawn,verify_after_capture=self._launch_custody.verify_after_capture,HeldNativeProcess="),
    ])
    change(content, "probe_session.py", [
        ("COMPONENT_NAMES=('spawn_native','HeldNativeProcess','NativeReadLocks')",
         "COMPONENT_NAMES=('spawn_native','verify_after_capture','HeldNativeProcess','NativeReadLocks')"),
        ("            self._guard('AFTER_ORIGINAL_NATIVE_CAPTURE');self.state='RUNNING';return self.status()",
         """            self._components['verify_after_capture'](self.process)
            self._guard('AFTER_ORIGINAL_NATIVE_CAPTURE');self.state='RUNNING';return self.status()"""),
    ])
    added = tuple((R18 / PACKAGE / name).as_posix().replace("/", "\\") for name in sorted(SUPPORT))
    change(content, "probe_legacy_reader.py", [
        (" spelling=raw.replace('/',chr(92))\n if spelling in (",
         " spelling=raw.replace('/',chr(92))\n if spelling in "+repr(added)+":return spelling\n if spelling in ("),
    ])


def build(output):
    need(Path(sys.executable) == PYTHON, "Wrong runtime")
    read(PYTHON, PYTHON_SHA)
    descriptors = [json.loads(read(R17 / f"candidate-descriptor-{operation}.json",pin))
                   for operation,pin in PINS.items()]
    first, second = descriptors
    need(first["rows"] == second["rows"] and first["invocation"] == second["invocation"], "Divergent input")
    originals = {row["path"]:read(row["path"],row["sha256"],row["byteLength"]) for row in first["rows"]}
    prefix = R17.as_posix() + "/"
    local = {name.removeprefix(prefix):raw for name,raw in originals.items() if name.startswith(prefix)}
    content = {name:move(raw.decode("utf-8")).encode("utf-8") for name,raw in local.items()}
    compose_parent(content)

    def pin(path, raw):
        return dict(path=path,sha256=digest(raw),byteLength=len(raw))

    def row(old):
        path = old["path"]
        raw = content[path.removeprefix(prefix)] if path.startswith(prefix) else read(path,old["sha256"],old["byteLength"])
        return dict(old,**pin(move(path),raw))

    preflight = json.loads(local["PREFLIGHT-PINS.json"])
    for name in ("current","pythonImage","nativeImage","rootPackage"):
        preflight[name] = row(preflight[name])
    preflight["originalCommonCodeRows"] = [row(item) for item in preflight["originalCommonCodeRows"]]
    content["PREFLIGHT-PINS.json"] = encode(preflight)
    embedded_name=PACKAGE+"probe_runtime_pins.py"
    source=local[embedded_name].decode("utf-8")
    assignments=[item for item in ast.parse(source).body
                 if isinstance(item,ast.Assign) and [getattr(t,"id",None) for t in item.targets]==["_DATA"]]
    need(len(assignments)==1,"Runtime pin format")
    data=json.loads(ast.literal_eval(assignments[0].value.args[0]))
    for key,value in data.items():
        data[key]=[row(item) for item in value] if isinstance(value,list) else row(value)
    lines=source.splitlines(keepends=True)
    lines[assignments[0].lineno-1]="_DATA=json.loads("+repr(json.dumps(data,ensure_ascii=True,separators=(",",":")))+")\n"
    content[embedded_name]="".join(lines).encode("utf-8")
    sources=json.loads(local["SOURCES-MANIFEST.json"])
    sources["root"]=move(sources["root"])
    for leaf in sorted(SUPPORT):
        sources["modules"].append({"name":"tools.scientific_transients."+leaf.removesuffix(".py"),
                                  "path":"tools/scientific_transients/"+leaf,"isPackage":False})
    # The additional modules must match the pinned loader's original exact field set.
    template_fields = set(sources["modules"][0])
    for module in sources["modules"]:
        raw=content["project/"+module["path"]]
        module.update(sha256=digest(raw),byteLength=len(raw))
        need(set(module)==template_fields,"Source manifest module schema")
    content["SOURCES-MANIFEST.json"]=encode(sources)
    implementation=digest(content["SOURCES-MANIFEST.json"])
    bootstrap=json.loads(local["BOOTSTRAP-MANIFEST.json"])
    bootstrap.update(sourcesManifestPath=move(bootstrap["sourcesManifestPath"]),sourcesManifestSha256=implementation)
    content["BOOTSTRAP-MANIFEST.json"]=encode(bootstrap)

    rows=[row(item) for item in first["rows"]]
    for leaf in sorted(SUPPORT):
        local_path=PACKAGE+leaf
        rows.append(pin((R18/local_path).as_posix(),content[local_path]))
    reports=[]
    for old in descriptors:
        ordinal=old["scope"]["operationRef"]
        scope=dict(old["scope"],operationRef=digest(("r18-bootstrap-operation:"+ordinal).encode())[:32],
                   sessionNonce=digest(("r18-bootstrap-session:"+old["scope"]["sessionNonce"]).encode())[:32],
                   implementationSha256=implementation)
        args=old["invocation"]["argv"][:]
        args[7]=move(args[7])
        args[8]=digest(content["BOOTSTRAP-MANIFEST.json"])
        descriptor=dict(old,rows=rows,scope=scope,implementationSha256=implementation,
                        modules={role:move(path) for role,path in old["modules"].items()},
                        plan=row(old["plan"]),storageCode=row(old["storageCode"]),
                        storageContract=row(old["storageContract"]),
                        invocation=dict(old["invocation"],argv=args))
        need(descriptor["plan"]["sha256"]==old["plan"]["sha256"],"Scientific plan changed")
        name=f"candidate-descriptor-{scope['operationRef']}.json"
        content[name]=encode(descriptor)
        reports.append(dict(operation=scope["operationRef"],descriptorSha256=digest(content[name])))
    for name,raw in content.items():
        if name.endswith(".py"):
            ast.parse(raw, filename=name)
    output.mkdir()
    for name,raw in content.items():
        path=output/name
        path.parent.mkdir(parents=True,exist_ok=True)
        with path.open("xb") as file:
            file.write(raw)
    need({r["path"]:read(r["path"],r["sha256"],r["byteLength"]) for r in first["rows"]}==originals,"R17 changed")
    print(json.dumps(dict(schema="BKL046_API_PROBE_R4_R18_PYTHON_CUSTODY_COMPOSITION_V1",
                          logicalRoot=R18.as_posix(),files=len(content),descriptorRows=len(rows),
                          pyModules=len(sources["modules"]),descriptors=reports,productionInstalled=False,
                          canonicalRegistryAccesses=0,nativeAdmissionRequested=False,pixInsightStarted=False),
                     sort_keys=True,indent=2))


if __name__=="__main__":
    build(Path(sys.argv[1]))
