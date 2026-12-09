"""Assemble an F06 candidate for review from already verified public trust bytes."""
import ast
import hashlib
import json
from pathlib import Path
import runpy
import sys
import types


root, common_root, helper, target, delta_dir = (Path(arg).resolve() for arg in sys.argv[1:6])
trust_pin = sys.argv[6]
if target.name != "pacchetto" or target.drive not in {"C:", "O:"} or target.exists():
    raise ValueError("Invalid staging target")
if hashlib.sha256(helper.read_bytes()).hexdigest() != 'bef2d8a78a06f97ff8e485874f67ffb2aad194b175230fbfbf46d057b8e9e7e9':
    raise ValueError("Refreeze helper differs")
base = runpy.run_path(str(helper))
checked, encode, digest = (base[name] for name in ("checked","encode","digest"))
trust_raw = sys.stdin.buffer.read(65537)
pin = digest(trust_raw)
if not 0 < len(trust_raw) <= 65536 or pin != trust_pin:
    raise ValueError("Verified trust bytes differ")
base["refreeze"](root, common_root, pin)
subject = json.loads(checked(root / "review-subject.json", base["BASELINE"]))
common = json.loads(checked(common_root / "COMMON-SUBJECT.proposto.json", base["COMMON"]))
binding = subject["bootstrapBinding"]
original_members = dict(subject["launcherMembersSha256"])
members = subject["launcherMembersSha256"]
delta = json.loads(checked(delta_dir / "delta.json", '0f9758a6a58c629aa023c65d0bba84e8f0a4ed00bdDB89170cf351b6dbfcc061'.lower()))
changed = delta["changedLauncherMembers"]
if (delta["baseSubjectSha256"] != base["BASELINE"] or
        set(changed) != {"operator-sequence.cjs", "run-entry.cjs"} or
        any(record["from"] != original_members[name] or record["from"] == record["to"]
            for name, record in changed.items())):
    raise ValueError("Unexpected launcher delta")
old, new = root / "package", target / "package"
sources = json.loads(checked(old / "sources.json", binding["sourcesManifestSha256"]))
boot = json.loads(checked(old / "bootstrap-manifest.json", binding["bootstrapManifestSha256"]))


def write(leaf, raw):
    dest = target / leaf
    dest.parent.mkdir(parents=True, exist_ok=True)
    with dest.open("xb") as stream:
        stream.write(raw)
    if dest.read_bytes() != raw:
        raise ValueError("Staged file differs")


for name, value in original_members.items():
    raw = checked(root / "launcher" / name, value)
    if name in changed:
        value = changed[name]["to"]
        raw = checked(delta_dir / name, value)
        members[name] = value
    write(Path("launcher") / name, raw)
write(Path("launcher/launcher-manifest.json"),encode(members))
write(Path("package/bootstrap.py"),checked(old / "bootstrap.py",binding["bootstrapSourceSha256"]))
write(Path("package/loader.py"),checked(old / "loader.py",binding["loaderSha256"]))
parent_count = 0
for record in sources["modules"]:
    leaf = Path(record["path"])
    raw = checked(old / leaf,record["sha256"])
    if record["name"] == base["PARENT"]:
        parent_count += 1
        raw = base["patch_parent"](raw,pin,members["authority.cjs"])
        before = b"REVIEWED_LAUNCHER = decode(" + repr(encode(original_members)).encode("ascii") + b")"
        after = b"REVIEWED_LAUNCHER = decode(" + repr(encode(members)).encode("ascii") + b")"
        if raw.count(before) != 1:
            raise ValueError("Original parent launcher declaration differs")
        raw = raw.replace(before, after)
        ast.parse(raw)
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
if python_subject != digest(subject_raw) or python_subject == base["BASELINE"]:
    raise ValueError("Pinned Python reviewed a different subject")
print(json.dumps(dict(f06=digest(subject_raw), common=digest(encode(common)), trust=pin,
                      ledger=ledger, filesVerified=len(sources["modules"])+len(members),
                      pythonSubject=python_subject, productionApproved=False)))
