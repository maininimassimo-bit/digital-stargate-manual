"""Build a separate API-probe candidate for the verified signer runtime."""

import ast
from hashlib import sha256
import json
from pathlib import Path
import sys


WORK = Path("O:/dsg-shared-runtime-v3")
BASE = WORK / "calibration-api-probe-integration-20261117-r1"
ORIGINAL = BASE / "vm-dsg-shared-candidata-v16-d0de045ea93d293e8e3f517f8fb3b73b"
CANDIDATE = BASE / "vm-dsg-shared-candidata-python-r17-20261207"
PYTHON = Path("C:/Program Files/DSG-MARS-v12-Signer/python/python.exe")
PYTHON_SHA = "c42d93504af87179011bdf7cbd81a1fd1e834ce8df36e49e34f12148e32c368d"
PINS = {
    "a70f42a6b3039e1912efc59646b9dc41": "d9e1ebaf520a473a0e1773aac63609f09746857ac33072a2f43e50f1bc91345a",
    "70b7974e4a8f06ae1b82ed004e7db25c": "048c2a30302b31c8dfa4688e1a771fb0ad0be9b0511f873d664b247bbe316e27",
}


def digest(raw):
    return sha256(raw).hexdigest()


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def encode(value):
    return (json.dumps(value, ensure_ascii=True, indent=2) + "\n").encode("ascii")


def check(row):
    raw = Path(row["path"]).read_bytes()
    need(digest(raw) == row["sha256"] and len(raw) == row["byteLength"], row["path"])
    return raw


def validate_tree(descriptor):
    return {row["path"]: check(row) for row in descriptor["rows"]}


def build(target):
    need(Path(sys.executable) == PYTHON, "Wrong generator runtime")
    image = PYTHON.read_bytes()
    need(digest(image) == PYTHON_SHA, "Unqualified Python")
    originals = {}
    for operation, pin in PINS.items():
        path = WORK / f"BKL051-scientific-descriptor-{operation}.json"
        raw = path.read_bytes()
        need(digest(raw) == pin, str(path))
        originals[operation] = json.loads(raw)
    first, second = originals.values()
    need(first["rows"] == second["rows"] and first["invocation"] == second["invocation"], "Divergent closures")
    inputs = validate_tree(first)
    prefix = ORIGINAL.as_posix() + "/"
    existing = {name.removeprefix(prefix): raw for name, raw in inputs.items() if name.startswith(prefix)}
    need(set(existing) == {path.relative_to(ORIGINAL).as_posix() for path in ORIGINAL.rglob("*")
                           if path.is_file()}, "Candidate contains unpinned files")
    bootstrap = json.loads(existing["BOOTSTRAP-MANIFEST.json"])
    old_python = bootstrap["pythonExecutable"]
    old_sha = bootstrap["pythonExecutableSha256"]
    new_python = PYTHON.as_posix()

    def move(value):
        return value.replace(ORIGINAL.as_posix(), CANDIDATE.as_posix())

    def rewrite(raw):
        source = raw.decode("utf8")
        for old, new in ((ORIGINAL.as_posix(), CANDIDATE.as_posix()), (old_python, new_python)):
            source = source.replace(old, new)
            for separator in (chr(92) * 2, chr(92)):
                source = source.replace(old.replace("/", separator), new.replace("/", separator))
        return source.replace(old_sha, PYTHON_SHA).encode("utf8")

    content = {name: rewrite(raw) for name, raw in existing.items()}

    def row(old):
        path = old["path"]
        if path.startswith(prefix):
            raw = content[path.removeprefix(prefix)]
        elif path == old_python:
            raw = image
        else:
            raw = check(old)
        return dict(old, path=new_python if path == old_python else move(path),
                    byteLength=len(raw), sha256=digest(raw))

    core_pins = json.loads(existing["PREFLIGHT-PINS.json"])
    for name in ("current", "pythonImage", "nativeImage", "rootPackage"):
        core_pins[name] = row(core_pins[name])
    core_pins["originalCommonCodeRows"] = [row(item) for item in core_pins["originalCommonCodeRows"]]
    content["PREFLIGHT-PINS.json"] = encode(core_pins)

    embedded_path = "project/tools/scientific_transients/probe_runtime_pins.py"
    source = existing[embedded_path].decode("utf8")
    assignments = [node for node in ast.parse(source).body
                   if isinstance(node, ast.Assign) and [getattr(t, "id", None) for t in node.targets] == ["_DATA"]]
    need(len(assignments) == 1, "Embedded runtime pin format")
    data_line = assignments[0].lineno - 1
    embedded = json.loads(ast.literal_eval(assignments[0].value.args[0]))
    for key, value in embedded.items():
        embedded[key] = [row(item) for item in value] if isinstance(value, list) else row(value)
    lines = source.splitlines(keepends=True)
    lines[data_line] = "_DATA=json.loads(" + repr(json.dumps(embedded, ensure_ascii=True,
                                                            separators=(",", ":"))) + ")\n"
    content[embedded_path] = "".join(lines).encode("utf8")

    sources = json.loads(existing["SOURCES-MANIFEST.json"])
    sources["root"] = move(sources["root"])
    for module in sources["modules"]:
        raw = content["project/" + module["path"]]
        module.update(sha256=digest(raw), byteLength=len(raw))
    content["SOURCES-MANIFEST.json"] = encode(sources)
    implementation = digest(content["SOURCES-MANIFEST.json"])
    bootstrap.update(pythonExecutable=new_python, pythonVersion=sys.version, pythonExecutableSha256=PYTHON_SHA,
                     sourcesManifestPath=move(bootstrap["sourcesManifestPath"]), sourcesManifestSha256=implementation)
    content["BOOTSTRAP-MANIFEST.json"] = encode(bootstrap)

    candidate_rows = [row(item) for item in first["rows"]]
    differences = []
    for operation, old in originals.items():
        invocation = old["invocation"]["argv"][:]
        invocation[7] = move(invocation[7])
        invocation[8] = digest(content["BOOTSTRAP-MANIFEST.json"])
        scope = dict(old["scope"], implementationSha256=implementation,
                     operationRef=digest(("r17-operation:" + operation).encode())[:32],
                     sessionNonce=digest(("r17-session:" + old["scope"]["sessionNonce"]).encode())[:32])
        need(scope["operationRef"] not in originals, "Historic operation reused")
        desc = dict(old, rows=candidate_rows, scope=scope, implementationSha256=implementation,
                    modules={role: move(path) for role, path in old["modules"].items()},
                    plan=row(old["plan"]), storageCode=row(old["storageCode"]),
                    storageContract=row(old["storageContract"]),
                    invocation=dict(executable=new_python, argv=invocation))
        need(desc["plan"]["sha256"] == old["plan"]["sha256"], "Unexpected change to the scientific plan")
        name = f"candidate-descriptor-{scope['operationRef']}.json"
        content[name] = encode(desc)
        differences.append(dict(oldDescriptorSha256=PINS[operation], name=name, candidateSha256=digest(content[name])))

    for name, raw in content.items():
        if name.endswith((".py", ".cjs", ".json")):
            need(all(token.encode() not in raw for token in ("v26-1119-907", old_sha, ORIGINAL.name)), name)
        if name.endswith(".py"):
            ast.parse(raw, filename=name)
    target.mkdir()
    for name, raw in content.items():
        dest = target / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        with dest.open("xb") as stream:
            stream.write(raw)

    need(validate_tree(first) == inputs, "Original files changed")
    result = dict(schema="BKL046_API_PROBE_R4_PYTHON_CANDIDATE_V1", candidateRoot=CANDIDATE.as_posix(),
        mode="OFFLINE_CANDIDATE_NO_APPROVAL", pythonSha256=PYTHON_SHA,
        descriptors=differences, files=len(content), uniqueDescriptorRows=len(candidate_rows),
        pythonModules=len(sources["modules"]), changedSourceFiles=sorted(
            name for name, raw in existing.items() if raw != content[name]),
        formerCandidateIntact=True, gateAccessed=False, admissionRequested=False, pixInsightStarted=False)
    print(json.dumps(result, sort_keys=True, indent=2))


if __name__ == "__main__":
    build(Path(sys.argv[1]))