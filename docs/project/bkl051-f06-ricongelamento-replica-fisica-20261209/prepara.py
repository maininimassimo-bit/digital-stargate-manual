"""Create a disposable on-disk fixture for the F06 trust refreeze."""
import json
from pathlib import Path
import runpy
import sys


root, common_root, helper, trust, target = (Path(arg).resolve() for arg in sys.argv[1:])
assert target.name == "replica-offline" and target.drive == "C:" and not target.exists()
base = runpy.run_path(str(helper))
checked, encode, digest = (base[name] for name in ("checked","encode","digest"))
trust_raw = trust.read_bytes()
pin = digest(trust_raw)
base["refreeze"](root, common_root, pin)
subject = json.loads(checked(root / "review-subject.json", base["BASELINE"]))
common = json.loads(checked(common_root / "COMMON-SUBJECT.proposto.json", base["COMMON"]))
binding = subject["bootstrapBinding"]
members = subject["launcherMembersSha256"]
old, new = root / "package", target / "package"
sources = json.loads(checked(old / "sources.json", binding["sourcesManifestSha256"]))
boot = json.loads(checked(old / "bootstrap-manifest.json", binding["bootstrapManifestSha256"]))


def write(leaf, raw):
    dest = target / leaf
    dest.parent.mkdir(parents=True, exist_ok=True)
    with dest.open("xb") as stream:
        stream.write(raw)
    assert dest.read_bytes() == raw


for name, value in members.items():
    write(Path("launcher") / name, checked(root / "launcher" / name,value))
write(Path("launcher/launcher-manifest.json"),encode(members))
write(Path("package/bootstrap.py"),checked(old / "bootstrap.py",binding["bootstrapSourceSha256"]))
write(Path("package/loader.py"),checked(old / "loader.py",binding["loaderSha256"]))
for record in sources["modules"]:
    leaf = Path(record["path"])
    raw = checked(old / leaf,record["sha256"])
    if record["name"] == base["PARENT"]:
        raw = base["patch_parent"](raw,pin,members["authority.cjs"])
        record.update(sha256=digest(raw),byteLength=len(raw))
    write(Path("package") / leaf,raw)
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
write(Path("COMMON-SUBJECT.fixture.json"),encode(common))
print(json.dumps(dict(f06=digest(subject_raw), common=digest(encode(common)), trust=pin,
                      filesVerified=len(sources["modules"])+len(members), fixtureOnly=True)))
