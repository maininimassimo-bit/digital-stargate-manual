"""Compose an isolated F06 PREPARE fixture around the runtime-aligned freezer."""
import ast
from hashlib import sha256
import json
import os
from pathlib import Path
import sys

import types

freezer = Path(__file__).with_name("congela.py")
freezer_bytes = freezer.read_bytes()
if sha256(freezer_bytes).hexdigest() != "8a2bd26aeef43b3505880e9255de9c5043b081a7892f797f57325ed1b3116525":
    raise ValueError("Unexpected freezer")
congela = types.ModuleType("congela")
congela.__file__ = str(freezer)
exec(compile(freezer_bytes, str(freezer), "exec"), congela.__dict__)


def digest(value):
    return sha256(value).hexdigest()


def encode(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("ascii")


def assignment(tree, name):
    return next(node.value for node in tree.body if isinstance(node, ast.Assign)
                and any(isinstance(target, ast.Name) and target.id == name for target in node.targets))


def main():
    base, launcher, trial, node = map(Path, sys.argv[1:5])
    node_pin, python_pin = sys.argv[5:7]
    output = trial / "vm-output"
    ledger = trial / "ledger"
    package = trial / "package"
    output.mkdir()
    ledger.mkdir()
    congela.freeze(base, launcher, package, output, node, ledger, node_pin,
                   os.environ["F06_TEST_TRUST_PIN"], python_pin)

    entry = package / congela.ENTRY
    index_path = package / "sources.json"
    manifest_path = package / "bootstrap-manifest.json"
    text = entry.read_text("ascii")
    anchor = "        authority=authority_factory_from_stream(stream,deployment=DEPLOYMENT)"
    if text.count(anchor) != 1:
        raise ValueError("Unexpected parent observer")
    observer = (
        "        from pathlib import Path\n"
        "        from .r4_parent_observer import _observe\n"
        "        from .collect_guardian_binding import coordinator_module\n"
        "        toolhelp = coordinator_module().toolhelp\n"
        "        authority = authority_factory_from_stream(stream, deployment=DEPLOYMENT,\n"
        "            read_live_factory=lambda **kw: lambda: _observe(Path("
        + repr(str(trial / "synthetic-state")) + "), toolhelp, **kw))"
    )
    text = text.replace(anchor, observer)
    tree = ast.parse(text)
    changed = text.encode("ascii")
    entry.write_bytes(changed)
    material = ast.literal_eval(assignment(tree, "MATERIAL").args[0])
    index = json.loads(index_path.read_bytes())
    for module in index["modules"]:
        if module["path"] == congela.ENTRY:
            module.update(sha256=digest(changed), byteLength=len(changed))
    index_raw = encode(index)
    index_path.write_bytes(index_raw)
    manifest = json.loads(manifest_path.read_bytes())
    manifest["sourcesManifestSha256"] = digest(index_raw)
    raw = encode(manifest)
    manifest_path.write_bytes(raw)
    bootstrap = package / "bootstrap.py"
    literal = ast.literal_eval(assignment(ast.parse(bootstrap.read_bytes()), "ENTRY"))
    if digest(literal.encode("ascii")) != manifest["entrySha256"]:
        raise ValueError("Unexpected bootstrap literal")
    spec = dict(python=sys.executable, argv=["-I", "-S", "-B", "-c", literal, str(bootstrap),
                                           manifest["bootstrapSha256"], str(manifest_path), digest(raw)],
                entry=congela.ENTRY, entryCandidateSha256=digest(changed), materialSha256=digest(material),
                moduleCount=len(index["modules"]), absentOutputNativeWork=str(output / "native-work"))
    with (trial / "test-invocation.json").open("xb") as stream:
        stream.write(encode(spec))


if __name__ == "__main__":
    main()
