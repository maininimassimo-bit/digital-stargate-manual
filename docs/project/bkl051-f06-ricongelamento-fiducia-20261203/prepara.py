from hashlib import sha256
import ast
import json
from pathlib import Path
import sys


INTEGRATOR_PIN = "dc3f19d99b14f3c2fb86403a51930c61845106332c60c434d32de912233a6be9"
PYTHON_PIN = "c42d93504af87179011bdf7cbd81a1fd1e834ce8df36e49e34f12148e32c368d"
NODE_PIN = "b29e0c4f4f9ebcd1aabc5824a0ac8993b407733c3531d6f486bcc0f39051c484"


def digest(data):
    return sha256(data).hexdigest()


def main(stage, integrator, base, original_launcher, freezer, corrections, node, trust_pin):
    if stage.drive.upper() != "O:" or not stage.name.startswith("BKL051-F06-trust-rehearsal-"):
        raise ValueError("Invalid fixture boundary")
    raw = integrator.read_bytes()
    if digest(raw) != INTEGRATOR_PIN:
        raise ValueError("Integrator differs from record")
    env = {"__name__": "pinned_integrator", "__file__": str(integrator)}
    exec(compile(raw, str(integrator), "exec"), env)
    encode, checked = env["encode"], env["checked"]
    launcher, output, ledger, target = (stage / s for s in ("launcher", "output", "ledger", "package"))
    for folder in (output, ledger):
        folder.mkdir(exist_ok=True)
        if any(folder.iterdir()):
            raise ValueError("Expected empty rehearsal directory")
    if target.exists():
        raise ValueError("Expected unused package path")
    scope = env["modify_freezer"](freezer, corrections)
    if not launcher.exists():
        scope["LAUNCHER_PIN"] = env["stage_launcher"](original_launcher, corrections, launcher)
    else:
        scope["LAUNCHER_PIN"] = digest((launcher / "launcher-manifest.json").read_bytes())
        if scope["LAUNCHER_PIN"] != "3d5ccac6e9e68e97a01e281926ae5293527eb7fd674e2a60f390b06673ad8296":
            raise ValueError("Rehearsal launcher differs from integrated candidate")
    scope["freeze"](base, launcher, target, output, node, ledger, NODE_PIN, trust_pin, PYTHON_PIN)
    manifest_raw = (target / "bootstrap-manifest.json").read_bytes()
    manifest = json.loads(manifest_raw)
    binding = dict(bootstrapManifestSha256=digest(manifest_raw),
                   bootstrapEntrySha256=manifest["entrySha256"], bootstrapSourceSha256=manifest["bootstrapSha256"],
                   loaderSha256=manifest["loaderSha256"], sourcesManifestSha256=manifest["sourcesManifestSha256"],
                   expectedPythonVersion=manifest["pythonVersion"], pythonExecutable=manifest["pythonExecutable"],
                   pythonExecutableSha256=manifest["pythonExecutableSha256"])
    index = json.loads(checked(target / "sources.json", binding["sourcesManifestSha256"]))
    members = {row["path"]: row["sha256"] for row in index["modules"]}
    if len(members) != 125 or Path(index["root"]) != target:
        raise ValueError("Invalid Python source map")
    for row in index["modules"]:
        if len(checked(target / row["path"], row["sha256"])) != row["byteLength"]:
            raise ValueError("Pinned Python source size changed")
    entry = scope["ENTRY"]
    tree = ast.parse((target / entry).read_bytes())
    literals = {n.targets[0].id: n.value for n in tree.body if isinstance(n, ast.Assign)}
    deploy = json.loads(ast.literal_eval(literals["DEPLOYMENT"].args[0]))
    policy = json.loads(bytes.fromhex(ast.literal_eval(literals["LAUNCHER_POLICY_HEX"])))
    material = json.loads(ast.literal_eval(literals["MATERIAL"].args[0]))
    if deploy["trustSha256"] != trust_pin or policy["trustSha256"] != trust_pin:
        raise ValueError("New trust pin did not reach both Python bindings")
    libraries = material["nativeLibraries"]
    if len(libraries) != 18:
        raise ValueError("Unexpected native library count")
    for row in libraries:
        if len(checked(Path(row["path"]), row["sha256"])) != row["byteLength"]:
            raise ValueError("Pinned native library size changed")
    subject = dict(protocol="DSG_BKL051_F06_REVIEW_SUBJECT_V2", bootstrapBinding=binding,
                   launcherMembersSha256=json.loads((launcher / "launcher-manifest.json").read_bytes()))
    print(json.dumps(dict(subject=subject, subjectSha256=digest(encode(subject)), members=members,
                          deployment=deploy, policy=policy, materialSha256=digest(encode(material)), entry=entry)))


if __name__ == "__main__":
    main(*(Path(x) for x in sys.argv[1:8]), sys.argv[8])
