"""Assemble an F06 candidate for review from already verified public trust bytes."""
import ast
import hashlib
import json
from pathlib import Path
import runpy
import sys
import types


root, common_root, frozen_common, helper, target = (Path(arg).resolve() for arg in sys.argv[1:6])
trust_pin = sys.argv[6]
mode = sys.argv[7]
if (target.name != "pacchetto" or target.drive not in {"C:", "O:"}
        or mode not in {"write","verify"} or target.exists() != (mode == "verify")):
    raise ValueError("Invalid staging target")
if hashlib.sha256(helper.read_bytes()).hexdigest() != 'bef2d8a78a06f97ff8e485874f67ffb2aad194b175230fbfbf46d057b8e9e7e9':
    raise ValueError("Refreeze helper differs")
base = runpy.run_path(str(helper))
checked, encode, digest = (base[name] for name in ("checked","encode","digest"))
trust_raw = sys.stdin.buffer.read(65537)
pin = digest(trust_raw)
if not 0 < len(trust_raw) <= 65536 or pin != trust_pin:
    raise ValueError("Verified trust bytes differ")
baseline = 'e40556b696ef2297413902544d9bb075e8a429459fc1e714dee1ab16808061e9'
common_pin = '62524540b357e39bae11913c365d8185a19237190d0e4c96b7a5721f52b3e259'
if pin in {base["SENTINEL"], "0"*64}:
    raise ValueError("Non-operational trust pin")
subject = json.loads(checked(root / "review-subject.json", baseline))
common = json.loads(checked(frozen_common, common_pin))
if common['f06SubjectSha256'] != baseline or len(common['fileSha256']) != 17:
    raise ValueError("Frozen common subject differs")
for name, member_pin in common['fileSha256'].items():
    checked(common_root / 'pacchetto' / name, member_pin)
binding = subject["bootstrapBinding"]
members = subject["launcherMembersSha256"]
if (len(members) != 23
        or members.get("operator-sequence.cjs") != "684e78a9dfacd0ff3b760df100bf04b90e7d379749f4d62f2488701bcccc1e46"
        or members.get("run-entry.cjs") != "3097d6901a20e482d4a0867bf1c485f89bd66570735f53e6c01c77def0c0351d"):
    raise ValueError("Frozen 240 second launcher differs")
old, new = root / "package", target / "package"
sources = json.loads(checked(old / "sources.json", binding["sourcesManifestSha256"]))
boot = json.loads(checked(old / "bootstrap-manifest.json", binding["bootstrapManifestSha256"]))
if Path(sources["root"]) != old or len(sources["modules"]) != 125:
    raise ValueError("Frozen Python index differs")


def write(leaf, raw):
    dest = target / leaf
    if mode == "write":
        dest.parent.mkdir(parents=True, exist_ok=True)
        with dest.open("xb") as stream:
            stream.write(raw)
    if dest.read_bytes() != raw:
        raise ValueError("Staged file differs")


for name, value in members.items():
    write(Path("launcher") / name, checked(root / "launcher" / name, value))
write(Path("launcher/launcher-manifest.json"),encode(members))
write(Path("package/bootstrap.py"),checked(old / "bootstrap.py",binding["bootstrapSourceSha256"]))
write(Path("package/loader.py"),checked(old / "loader.py",binding["loaderSha256"]))
parent_count = 0
for record in sources["modules"]:
    leaf = Path(record["path"])
    if leaf.is_absolute() or ".." in leaf.parts:
        raise ValueError("Frozen Python source path differs")
    raw = checked(old / leaf,record["sha256"])
    if len(raw) != record["byteLength"]:
        raise ValueError("Frozen Python source differs")
    if record["name"] == base["PARENT"]:
        parent_count += 1
        raw = base["patch_parent"](raw,pin,members["authority.cjs"])
        declaration = b"REVIEWED_LAUNCHER = decode(" + repr(encode(members)).encode("ascii") + b")"
        if raw.count(declaration) != 1:
            raise ValueError("Original parent launcher declaration differs")
        assignments = {node.targets[0].id: node.value for node in ast.parse(raw).body
                       if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name)}
        ledger = json.loads(bytes.fromhex(ast.literal_eval(assignments["LAUNCHER_POLICY_HEX"])))["ledger"]["path"]
        record.update(sha256=digest(raw),byteLength=len(raw))
    write(Path("package") / leaf,raw)
if parent_count != 1:
    raise ValueError("Unexpected parent count")
sources["root"] = str(new)
index = encode(sources)
binding["sourcesManifestSha256"] = digest(index)
boot.update(loaderPath=str(new / "loader.py"),sourcesManifestPath=str(new / "sources.json"),
            sourcesManifestSha256=binding["sourcesManifestSha256"])
boot_raw = encode(boot)
binding["bootstrapManifestSha256"] = digest(boot_raw)
subject_raw = encode(subject)
common["f06SubjectSha256"] = digest(subject_raw)
write(Path("package/sources.json"),index)
write(Path("package/bootstrap-manifest.json"),boot_raw)
write(Path("review-subject.json"),subject_raw)
write(Path("COMMON-SUBJECT.review.json"),encode(common))
write(Path("TRUST.json"),trust_raw)
loader_module = types.ModuleType("_dsg_f06_fixture_loader")
loader_bytes = checked(new / "loader.py", binding["loaderSha256"])
exec(compile(loader_bytes, str(new / "loader.py"), "exec"), loader_module.__dict__)
installed = loader_module.VerifiedSources(index, binding["sourcesManifestSha256"]).install()
installed.assert_intact()
from tools.scientific_transients.review_subject import review_subject

entry = ast.parse(installed.sources[base["PARENT"]][1])
declared = next(statement.value.args[0].value for statement in entry.body
                if isinstance(statement, ast.Assign) and isinstance(statement.targets[0], ast.Name)
                and statement.targets[0].id == "REVIEWED_LAUNCHER")
python_subject = review_subject(binding, json.loads(declared))
if python_subject != digest(subject_raw) or python_subject == baseline:
    raise ValueError("Pinned Python reviewed a different subject")
print(json.dumps(dict(f06=digest(subject_raw), common=digest(encode(common)), trust=pin, baseline=baseline, m51Budget=240,
                      ledger=ledger, filesVerified=len(sources["modules"])+len(members),
                      pythonSubject=python_subject, productionApproved=False)))
