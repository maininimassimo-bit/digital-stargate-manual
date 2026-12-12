from hashlib import sha256
import ast
import json
from pathlib import Path
import shutil
import sys

FREEZER_PIN = "8a2bd26aeef43b3505880e9255de9c5043b081a7892f797f57325ed1b3116525"
PATCHES = {
    "console-review-gate.cjs": (
        "2662441faa41f4bc6af2f2bde2995c2316d3753c13bac64d6bb34f28ed1fa48e",
        "430d5fbac97cbb35128d6b00a65e53f981aa96dbaaffa39545fada35d59a55be"),
    "calibration_pair_events.py": (
        "194491c96d3a95ae573532d32dc58a0bac247460165675806f21d05540a8c032",
        "9af1b22b85d975e335e5c1ddbbb39511ddef6198ce894c61f0fc665cbdef8c66"),
    "native_calibration_pair_statistics.jsh": (
        "d621849911d073b2872d3e80a8f5febce2e916b9296a7f43350f769d7a89ee97",
        "137b63c99242010e7f4eb02d64e94a111484f1f3fdd48396d18a9f67ec628bf2"),
}
ORIGINAL_LAUNCHER_MANIFEST = "cc6db923860b1c5e2b4d8cde19b29f25b0092ecfbaa51fa18618d271df91542e"

def digest(data):
    return sha256(data).hexdigest()


def encode(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("ascii")


def checked(path, expected):
    data = path.read_bytes()
    if digest(data) != expected:
        raise ValueError(f"Pin differs: {path.name}")
    return data


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as stream:
        stream.write(data)
    checked(path, digest(data))


def stage_launcher(previous, corrections, dest):
    members = json.loads(checked(previous/"launcher-manifest.json", ORIGINAL_LAUNCHER_MANIFEST))
    if len(members) != 24:
        raise ValueError("Launcher scope")
    for name,pin in list(members.items()):
        data = checked(previous/name, pin)
        if name == "console-review-gate.cjs":
            old,new = PATCHES[name]
            if pin != old:
                raise ValueError("Unexpected console gate member")
            data = checked(corrections/name,new)
            members[name] = new
        write(dest/name,data)
    result = encode(members)
    write(dest/"launcher-manifest.json",result)
    return digest(result)


def modify_freezer(freezer, corrections):
    source = checked(freezer,FREEZER_PIN).decode("ascii")
    def replace(old,new):
        nonlocal source
        if source.count(old) != 1:
            raise ValueError("Unexpected freezer boundary")
        source = source.replace(old,new)
    replace('    source = files[ENTRY].decode("ascii")',
            '    replace_event_module(files, index)\n    source = files[ENTRY].decode("ascii")')
    replace('    st = output.stat()', '    freeze_libraries(material, target)\n    st = output.stat()')
    replace('    target.mkdir()', '    target.mkdir(exist_ok=True)')

    def replace_event_module(files,index):
        name = "calibration_pair_events.py"
        relative = "tools/scientific_transients/"+name
        old,new = PATCHES[name]
        if digest(files[relative]) != old:
            raise ValueError("Unexpected original event module")
        payload = checked(corrections/name,new)
        ast.parse(payload)
        files[relative] = payload
        rows = [row for row in index["modules"] if row["path"] == relative]
        if len(rows) != 1:
            raise ValueError("Unexpected event module index")
        rows[0].update(sha256=new,byteLength=len(payload))

    def freeze_libraries(material,target):
        rows = material["nativeLibraries"]
        if len(rows) != 18 or len({row["name"] for row in rows}) != 18:
            raise ValueError("Unexpected library inventory")
        for row in rows:
            name = row["name"]
            if Path(name).name != name or Path(row["path"]).name != name:
                raise ValueError("Unexpected library path")
            native = checked(Path(row["path"]),row["sha256"])
            if len(native) != row["byteLength"]:
                raise ValueError("Unexpected native library size")
            if name == "native_calibration_pair_statistics.jsh":
                old,new = PATCHES[name]
                if row["sha256"] != old:
                    raise ValueError("Unexpected original numeric module")
                native = checked(corrections/name,new)
            destination = target/"native"/name
            write(destination,native)
            row.update(path=destination.as_posix(),sha256=digest(native),byteLength=len(native))

    scope = {"__name__":"review_freezer", "__file__":str(freezer),
             "replace_event_module":replace_event_module,"freeze_libraries":freeze_libraries}
    exec(compile(source,str(freezer),"exec"),scope)
    return scope


def main(base,original_launcher,freezer,corrections,root,node,trust,trust_pin,python_pin,node_pin):
    if any(root.iterdir()):
        raise ValueError("Review staging root is not empty")
    trust_data = checked(trust,trust_pin)
    truth = json.loads(trust_data)
    if truth["protocol"] != "DSG_BKL051_F06_TRUST_V2" or len(
        {truth[name] for name in ("arbPublic","rqPublic","ownerPublic","supervisorPublic")}) != 4:
        raise ValueError("Unexpected trust inventory")
    scope = modify_freezer(freezer,corrections)
    launcher=root/"launcher"
    scope["LAUNCHER_PIN"] = stage_launcher(original_launcher,corrections,launcher)
    output,ledger=root/"output",root/"ledger"
    output.mkdir()
    ledger.mkdir()
    target=root/"package"
    report=scope["freeze"](base,launcher,target,output,node,ledger,node_pin,trust_pin,python_pin)
    manifest_raw=(target/"bootstrap-manifest.json").read_bytes()
    manifest=json.loads(manifest_raw)
    binding=dict(bootstrapManifestSha256=digest(manifest_raw), bootstrapEntrySha256=manifest["entrySha256"],
                 bootstrapSourceSha256=manifest["bootstrapSha256"], loaderSha256=manifest["loaderSha256"],
                 sourcesManifestSha256=manifest["sourcesManifestSha256"],
                 expectedPythonVersion=manifest["pythonVersion"],pythonExecutable=manifest["pythonExecutable"],
                 pythonExecutableSha256=manifest["pythonExecutableSha256"])
    members=json.loads((launcher/"launcher-manifest.json").read_bytes())
    subject=dict(protocol="DSG_BKL051_F06_REVIEW_SUBJECT_V2",bootstrapBinding=binding,
                 launcherMembersSha256=members)
    entry=target/scope["ENTRY"]
    tree=ast.parse(entry.read_bytes())
    material=next(json.loads(ast.literal_eval(node.value.args[0])) for node in tree.body
                  if isinstance(node,ast.Assign) and node.targets[0].id=="MATERIAL")
    for row in material["nativeLibraries"]:
        file=Path(row["path"])
        if file.parent != target/"native" or len(checked(file,row["sha256"]))!=row["byteLength"]:
            raise ValueError("Embedded native library binding")
    write(root/"review-subject.json",encode(subject))
    write(root/"receipt-review-only.json",encode(dict(report,
         reviewSubjectSha256=digest(encode(subject)),launcherManifestSha256=scope["LAUNCHER_PIN"],
         nativeLibraries=len(material["nativeLibraries"]),scope="REVIEW_ONLY_EPHEMERAL_TRUST",
         pixInsightStarted=False,productionQualified=False)))


if __name__=="__main__":
    main(*(Path(value) for value in sys.argv[1:8]),*sys.argv[8:])
