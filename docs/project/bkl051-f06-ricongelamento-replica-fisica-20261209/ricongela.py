"""Exercise a trust-only refreeze of the verified F06 and common candidates."""
import ast
from hashlib import sha256
import json
from pathlib import Path
import re
import sys


BASELINE = "8d61bcbae62d282d629440fa15996552f1a1968e7718a9a1e9b302d72572fe53"
COMMON = "83e9af4fb0dd0ff27ca2a8cfdb0c551fad388df6ee30a7af6cc51c0f509dd489"
SENTINEL = "b22c9b31c9ce3645d4f41dc2e2206f328e95d5defdb438294df07670ab61fea0"
PARENT = "tools.scientific_transients._calibration_pair_operator_entry"


def digest(data):
    return sha256(data).hexdigest()


def encode(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("ascii")


def checked(path, expected):
    raw = path.read_bytes()
    if digest(raw) != expected:
        raise ValueError(f"Hash mismatch for {path.name}")
    return raw


def patch_parent(raw, pin, verifier):
    tree = ast.parse(raw)
    names = {"DEPLOYMENT", "LAUNCHER_POLICY_HEX"}
    assignments = {}
    for statement in tree.body:
        if isinstance(statement, ast.Assign) and len(statement.targets) == 1:
            target = statement.targets[0]
            if isinstance(target, ast.Name) and target.id in names:
                if target.id in assignments:
                    raise ValueError("Duplicate policy declaration")
                assignments[target.id] = statement
    if set(assignments) != names:
        raise ValueError("Missing policy declaration")
    call = assignments["DEPLOYMENT"].value
    if not isinstance(call, ast.Call) or not isinstance(call.func, ast.Name) or call.func.id != "decode":
        raise ValueError("Unexpected deployment declaration")
    deployment = json.loads(ast.literal_eval(call.args[0]))
    policy = json.loads(bytes.fromhex(ast.literal_eval(assignments["LAUNCHER_POLICY_HEX"].value)))
    if any(value["trustSha256"] != SENTINEL or value["verifierSha256"] != verifier
           for value in (deployment, policy)):
        raise ValueError("Initial authority differs")
    deployment["trustSha256"] = pin
    policy["trustSha256"] = pin
    updates = {"DEPLOYMENT": f"decode({encode(deployment)!r})",
               "LAUNCHER_POLICY_HEX": json.dumps(encode(policy).hex())}
    lines = raw.decode("ascii").splitlines(keepends=True)
    for name in sorted(names, key=lambda value: assignments[value].lineno, reverse=True):
        statement = assignments[name]
        old_line = lines[statement.end_lineno - 1]
        newline = "\r\n" if old_line.endswith("\r\n") else "\n"
        lines[statement.lineno - 1:statement.end_lineno] = [f"{name} = {updates[name]}{newline}"]
    updated = "".join(lines).encode("ascii")
    ast.parse(updated)
    return updated


def refreeze(root, common_root, trust_pin):
    if not re.fullmatch(r"[0-9a-f]{64}", trust_pin) or trust_pin in ("0" * 64, SENTINEL):
        raise ValueError("Non-operational trust pin")
    subject = json.loads(checked(root / "review-subject.json", BASELINE))
    common = json.loads(checked(common_root / "COMMON-SUBJECT.proposto.json", COMMON))
    if common["f06SubjectSha256"] != BASELINE:
        raise ValueError("Common binding differs")
    for name, pin in common["fileSha256"].items():
        checked(common_root / "pacchetto" / name, pin)
    members = subject["launcherMembersSha256"]
    for name, pin in members.items():
        checked(root / "launcher" / name, pin)
    binding = subject["bootstrapBinding"]
    package = root / "package"
    index = json.loads(checked(package / "sources.json", binding["sourcesManifestSha256"]))
    boot = json.loads(checked(package / "bootstrap-manifest.json", binding["bootstrapManifestSha256"]))
    if Path(index["root"]) != package or boot["sourcesManifestSha256"] != binding["sourcesManifestSha256"]:
        raise ValueError("Bootstrap index differs")
    checked(package / "bootstrap.py", binding["bootstrapSourceSha256"])
    checked(package / "loader.py", binding["loaderSha256"])
    changed = []
    for row in index["modules"]:
        path = Path(row["path"])
        if path.is_absolute() or ".." in path.parts:
            raise ValueError("Unexpected source path")
        raw = checked(package / path, row["sha256"])
        if len(raw) != row["byteLength"]:
            raise ValueError("Source size differs")
        if row["name"] == PARENT:
            updated = patch_parent(raw, trust_pin, members["authority.cjs"])
            row.update(sha256=digest(updated), byteLength=len(updated))
            changed.append(row["name"])
    if changed != [PARENT]:
        raise ValueError("Parent missing or ambiguous")
    binding["sourcesManifestSha256"] = digest(encode(index))
    boot["sourcesManifestSha256"] = binding["sourcesManifestSha256"]
    binding["bootstrapManifestSha256"] = digest(encode(boot))
    new_f06 = digest(encode(subject))
    common["f06SubjectSha256"] = new_f06
    return dict(trustSha256=trust_pin, f06SubjectSha256=new_f06,
                commonSubjectSha256=digest(encode(common)), changedPythonSources=changed,
                verifiedPythonModules=len(index["modules"]), verifiedLauncherMembers=len(members),
                verifiedCommonMembers=len(common["fileSha256"]))


def main():
    root, common_root = (Path(arg).resolve() for arg in sys.argv[1:])
    pins = json.load(sys.stdin)
    a, b = [refreeze(root, common_root, pin) for pin in pins]
    if a != refreeze(root, common_root, pins[0]):
        raise ValueError("Non-deterministic refreeze")
    for field in ("f06SubjectSha256", "commonSubjectSha256"):
        if a[field] == b[field] or a[field] in (BASELINE, COMMON):
            raise ValueError(f"No cascade for {field}")
    for invalid in ("0" * 64, SENTINEL):
        try:
            refreeze(root, common_root, invalid)
        except ValueError as exc:
            if str(exc) != "Non-operational trust pin":
                raise
        else:
            raise ValueError("Invalid trust accepted")
    print(json.dumps(dict(runs=[a, b], reproducible=True, sentinelRejected=True,
                          candidatesWritten=False, admissionRequested=False, pixInsightStarted=False),
                     sort_keys=True))


if __name__ == "__main__":
    main()

