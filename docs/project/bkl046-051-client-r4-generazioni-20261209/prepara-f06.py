"""Freeze the same reviewed launcher index in the F06 Python parent and Node."""
from hashlib import sha256
import json
from pathlib import Path
import re
import shutil
import sys


def digest(raw):
    return sha256(raw).hexdigest()


def encode(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("ascii")


origin, launcher, destination = map(Path, sys.argv[1:])
assert destination.drive.upper() == "O:" and destination.is_absolute()
assert not destination.exists()
manifest_raw = (launcher / "launcher-manifest.json").read_bytes()
assert digest(manifest_raw) == "0a85dadce9fef618f3a58461cdb61af97c40daa5624ef267a4a1e0f1368c18d5"
members = json.loads(manifest_raw)
assert len(members) == 23 and encode(members) == manifest_raw
for name, pin in members.items():
    assert digest((launcher / name).read_bytes()) == pin, name
sources_raw = (origin / "sources.json").read_bytes()
assert digest(sources_raw) == "a16b9bfa80bd26ce7cd37a79a187fa4f9515885ddcf075a944f7623b919041fa"
boot_raw = (origin / "bootstrap-manifest.json").read_bytes()
assert digest(boot_raw) == "2f881b8d5631c20ac990b11590e6d3415bb2ad01c530532072f6350b8a3235cd"
sources, boot = json.loads(sources_raw), json.loads(boot_raw)
assert Path(sources["root"]) == origin and len(sources["modules"]) == 125
package = destination / "package"
package.mkdir(parents=True)
launcher_target = destination / "launcher"
launcher_target.mkdir()
for name in (*members, "launcher-manifest.json"):
    shutil.copyfile(launcher / name, launcher_target / name)
changed = []
patches = {"tools.scientific_transients.r4_parent_observer"}
for row in sources["modules"]:
    leaf = Path(row["path"])
    assert not leaf.is_absolute() and ".." not in leaf.parts
    raw = (origin / leaf).read_bytes()
    assert len(raw) == row["byteLength"] and digest(raw) == row["sha256"]
    if row["name"] in patches:
        raw = (Path(__file__).parent / "finali/F06" / leaf.name).read_bytes()
        assert digest(raw) != row["sha256"]
        row.update(sha256=digest(raw), byteLength=len(raw))
        changed.append(leaf.as_posix())
    file = package / leaf
    file.parent.mkdir(parents=True,exist_ok=True)
    file.write_bytes(raw)

assert len(changed) == len(patches)
for source, field in [("bootstrap.py", "bootstrapSha256"), ("loader.py", "loaderSha256")]:
    raw = (origin / source).read_bytes()
    assert digest(raw) == boot[field]
    (package / source).write_bytes(raw)
sources["root"] = str(package)
frozen = encode(sources)
(package / "sources.json").write_bytes(frozen)
boot.update(loaderPath=str(package / "loader.py"), sourcesManifestPath=str(package / "sources.json"),
            sourcesManifestSha256=digest(frozen))
manifest = encode(boot)
(package / "bootstrap-manifest.json").write_bytes(manifest)
binding = dict(bootstrapManifestSha256=digest(manifest), bootstrapEntrySha256=boot["entrySha256"],
               bootstrapSourceSha256=boot["bootstrapSha256"], loaderSha256=boot["loaderSha256"],
               sourcesManifestSha256=boot["sourcesManifestSha256"],expectedPythonVersion=boot["pythonVersion"],
               pythonExecutable=Path(boot["pythonExecutable"]).as_posix(),pythonExecutableSha256=boot["pythonExecutableSha256"])
subject = encode(dict(protocol="DSG_BKL051_F06_REVIEW_SUBJECT_V2",bootstrapBinding=binding,launcherMembersSha256=members))
(destination / "review-subject.json").write_bytes(subject)
print(json.dumps(dict(subjectSha256=digest(subject),modifiedSources=changed,pythonModules=len(sources["modules"]),
                      launcherMembers=len(members),nativeEntryInvoked=False,admissionRequested=False),sort_keys=True))
