"""Freeze canonical F06 parent source against a supplied, independently pinned trust."""
import ast
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import sys

BASE_PIN = "5e80adc578b70834c8b878917d9b9c4736d4290f5bb64e613424379d2947d722"
LAUNCHER_PIN = "cc6db923860b1c5e2b4d8cde19b29f25b0092ecfbaa51fa18618d271df91542e"
ENTRY = "tools/scientific_transients/_calibration_pair_operator_entry.py"
HEX = re.compile(r"[0-9a-f]{64}")


def digest(raw):
    return sha256(raw).hexdigest()


def encode(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("ascii")


def plain(path, directory=False):
    for item in (path, *path.parents):
        stat = item.lstat()
        if item.is_symlink() or getattr(stat, "st_file_attributes", 0) & 0x400:
            raise ValueError(f"Unexpected path alias: {item}")
    if not (path.is_dir() if directory else path.is_file() and path.stat().st_nlink == 1):
        raise ValueError(f"Unexpected object type: {path}")


def read(path, pin, size=None):
    plain(path)
    raw = path.read_bytes()
    if digest(raw) != pin or (size is not None and len(raw) != size):
        raise ValueError(f"Pinned bytes changed: {path}")
    return raw


def freeze(base, launcher, target, output, node, ledger, node_pin, trust_pin, python_pin):
    if os.environ.get("COMPUTERNAME", "").upper() != "DSG-SHARED":
        raise ValueError("Wrong VM")
    for item in (base, launcher, target.parent, output, ledger):
        plain(item, directory=True)
    if target.exists() or any(output.iterdir()) or not HEX.fullmatch(trust_pin):
        raise ValueError("Expected new package, empty output and external trust pin")
    if HEX.fullmatch(python_pin) is None:
        raise ValueError("An exact Python executable pin is required")
    python = Path(sys.executable)
    read(python, python_pin)
    node_raw = read(node, node_pin)
    manifest = json.loads(read(base/"bootstrap-manifest.json", BASE_PIN))
    index = json.loads(read(base/"sources.json", manifest["sourcesManifestSha256"]))
    members = json.loads(read(launcher/"launcher-manifest.json", LAUNCHER_PIN))
    for name,pin in members.items():
        read(launcher/name,pin)
    files = {name:read(base/name,manifest[field]) for name,field in (
        ("bootstrap.py","bootstrapSha256"), ("loader.py","loaderSha256"))}
    for row in index["modules"]:
        files[row["path"]] = read(base/row["path"],row["sha256"],row["byteLength"])

    supervisor = "tools/scientific_transients/native_dark_supervisor.py"
    if digest(files[supervisor]) != "b10b39d42e93a96b810d7ff55218a453f6a93acefb99cc43e8a1a6b8e5d7ceac":
        raise ValueError("Unexpected supervisor base")
    replacement = read(Path(__file__).parent/"native_dark_supervisor.py", "8247747dd148c4d16fe45cab07508200db2d0bbe52014ffae19e43d445964452")
    ast.parse(replacement)
    files[supervisor] = replacement
    for row in index["modules"]:
        if row["path"] == supervisor:
            row.update(sha256=digest(replacement),byteLength=len(replacement))
    subject = "tools/scientific_transients/review_subject.py"
    if digest(files[subject]) != "947579d76f421b6d155a898ed2aad408bde7daf6832c6b0f95733127571724c4":
        raise ValueError("Unexpected review subject base")
    raw = files[subject]
    old = rb'type(name) is str and re.fullmatch(r"[a-z0-9-]+[.]cjs", name)'
    new = rb'type(name) is str and (name in {"custodia.py", "read-console.ps1", "window.ps1"} or re.fullmatch(r"[a-z0-9-]+[.]cjs", name))'
    if raw.count(old) != 1:
        raise ValueError("Unexpected launcher member discriminator")
    files[subject] = raw.replace(old, new)
    ast.parse(files[subject])
    for row in index["modules"]:
        if row["path"] == subject:
            row.update(sha256=digest(files[subject]),byteLength=len(files[subject]))

    source = files[ENTRY].decode("ascii")
    tree = ast.parse(source)
    assignments = {n.targets[0].id:n for n in tree.body if isinstance(n,ast.Assign)}
    material = json.loads(ast.literal_eval(assignments["MATERIAL"].value.args[0]))
    st = output.stat()
    material["root"] = output.as_posix()
    material["f06Storage"]["outputPin"] = dict(path=output.as_posix(),device=st.st_dev,
        inode=st.st_ino,creationNs=st.st_birthtime_ns)
    deployment = dict(nodeRecord=dict(path=node.as_posix(),sha256=node_pin,byteLength=len(node_raw)),
        verifierSha256=members["authority.cjs"],trustSha256=trust_pin)
    if ledger.drive.upper()!="O:" or trust_pin=="0"*64:
        raise ValueError("An exact ledger and authenticated trust pin are required")
    ledger_info=ledger.lstat()
    windows_device=ledger_info.st_dev & 0xFFFFFFFF
    ledger_id=f"{windows_device}:{ledger_info.st_ino}:{ledger_info.st_birthtime_ns}"
    policy=dict(ledger=dict(path=ledger.as_posix(),identity=ledger_id),
        trustSha256=trust_pin,verifierSha256=members["authority.cjs"])
    lines = source.splitlines(keepends=True)
    values = {"MATERIAL":material,"DEPLOYMENT":deployment,"REVIEWED_LAUNCHER":members}
    for name in sorted(values,key=lambda name:assignments[name].lineno,reverse=True):
        n = assignments[name]
        lines[n.lineno-1:n.end_lineno] = [f"{name}=decode({encode(values[name])!r})\n"]
    lines.insert(assignments["DEPLOYMENT"].lineno, "LAUNCHER_POLICY_HEX = "+
        json.dumps(encode(policy).hex())+"\n")
    source = "".join(lines)
    old = [line for line in source.splitlines() if "read_live_factory=lambda" in line]
    if len(old) != 1 or "synthetic-state" not in old[0]:
        raise ValueError("Unexpected parent observer")
    source = source.replace(old[0], "        authority=authority_factory_from_stream(stream,deployment=DEPLOYMENT)")
    source = source.replace("from pathlib import Path\n", "").replace(
        "from .r4_parent_observer import _observe, check_installation\n",
        "from .r4_parent_observer import check_installation\n").replace(
        "from .collect_guardian_binding import coordinator_module\n", "").replace(
        "    toolhelp=coordinator_module().toolhelp\n", "")
    if "synthetic-state" in source:
        raise ValueError("Isolated observer remained")
    ast.parse(source)
    files[ENTRY] = source.encode("ascii")
    for row in index["modules"]:
        if row["path"] == ENTRY:
            row.update(sha256=digest(files[ENTRY]),byteLength=len(files[ENTRY]))
    index["root"] = str(target)
    files["sources.json"] = encode(index)
    bootstrap_init = next(n for n in ast.parse(files["bootstrap.py"]).body
        if isinstance(n,ast.Assign) and n.targets[0].id=="ENTRY")
    if digest(ast.literal_eval(bootstrap_init.value).encode("ascii"))!=manifest["entrySha256"]:
        raise ValueError("Bootstrap invocation entry digest differs")
    manifest.update(pythonExecutable=python.as_posix(), pythonVersion=sys.version,
        pythonExecutableSha256=python_pin, loaderPath=str(target/"loader.py"),
        sourcesManifestPath=str(target/"sources.json"),sourcesManifestSha256=digest(files["sources.json"]))
    files["bootstrap-manifest.json"] = encode(manifest)
    target.mkdir()
    for name,raw in files.items():
        file = target/name
        file.parent.mkdir(parents=True,exist_ok=True)
        with file.open("xb") as stream:
            stream.write(raw)
        read(file,digest(raw),len(raw))
    return dict(modules=len(index["modules"]),launcherModules=len(members),
        bootstrapManifestSha256=digest(files["bootstrap-manifest.json"]),
        bootstrapEntrySha256=manifest["entrySha256"],loaderSha256=manifest["loaderSha256"],
        driverEntrySha256=digest(files[ENTRY]),parentObserver="canonical",
        processStarted=False,admissionRequested=False)


if __name__ == "__main__":
    base,launcher,target,output,node,ledger = map(Path,sys.argv[1:7])
    print(json.dumps(freeze(base,launcher,target,output,node,ledger,*sys.argv[7:])))
