"""Exercise the API-probe bootstrap with the replacement runtime in a scratch fixture."""

import ast
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile


DESCRIPTOR = Path("O:/dsg-shared-runtime-v3/BKL051-scientific-descriptor-a70f42a6b3039e1912efc59646b9dc41.json")
DESCRIPTOR_SHA = "d9e1ebaf520a473a0e1773aac63609f09746857ac33072a2f43e50f1bc91345a"
SIGNER_PYTHON = Path("C:/Program Files/DSG-MARS-v12-Signer/python/python.exe")
PYTHON_SHA = "c42d93504af87179011bdf7cbd81a1fd1e834ce8df36e49e34f12148e32c368d"
WITNESS = b"""def run(session):
    import json
    import sys
    binding = session.attest_bootstrap()
    assert session.assert_intact()
    sources = session.attest_sources()
    assert set(sources) == {"tools.witness", "_dsg_verified_bootstrap", "_dsg_pinned_source_loader"}
    print(json.dumps({"runtime": binding["pythonExecutableSha256"],
                      "isolated": bool(sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode),
                      "verifiedSources": len(sources)}, sort_keys=True))
"""


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def require(condition, label):
    if not condition:
        raise RuntimeError(label)


def pinned(path, expected):
    raw = Path(path).read_bytes()
    require(sha(raw) == expected, str(path))
    return raw


def encode(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=True).encode("ascii")


def test(root):
    require(Path(sys.executable) == SIGNER_PYTHON, "Wrong test runtime path")
    pinned(SIGNER_PYTHON, PYTHON_SHA)
    descriptor = json.loads(pinned(DESCRIPTOR, DESCRIPTOR_SHA))
    _, _, _, _, entry, bootstrap_path, bootstrap_sha, manifest_path, manifest_sha = descriptor["invocation"]["argv"]
    original = json.loads(pinned(manifest_path, manifest_sha))
    bootstrap = pinned(bootstrap_path, bootstrap_sha)
    loader = pinned(original["loaderPath"], original["loaderSha256"])
    entry_nodes = [item.value for item in ast.parse(bootstrap).body
                   if isinstance(item, ast.Assign)
                   and any(isinstance(target, ast.Name) and target.id == "ENTRY" for target in item.targets)]
    require(len(entry_nodes) == 1 and ast.literal_eval(entry_nodes[0]) == entry
            and sha(entry.encode("ascii")) == original["entrySha256"], "Different entry source")

    bootstrap_copy = root / "bootstrap.py"
    loader_copy = root / "loader.py"
    bootstrap_copy.write_bytes(bootstrap)
    loader_copy.write_bytes(loader)
    project = root / "project"
    witness = project / "tools" / "witness.py"
    witness.parent.mkdir(parents=True)
    witness.write_bytes(WITNESS)
    sources_path = root / "sources.json"
    sources = encode(dict(protocol="DSG_NATIVE_VERIFIED_SOURCES_V1", root=project.as_posix(),
        modules=[dict(name="tools.witness", path="tools/witness.py", sha256=sha(WITNESS),
                      byteLength=len(WITNESS), isPackage=False)]))
    sources_path.write_bytes(sources)
    manifest = dict(original, pythonVersion=sys.version, pythonExecutable=SIGNER_PYTHON.as_posix(),
        pythonExecutableSha256=PYTHON_SHA, loaderPath=loader_copy.as_posix(),
        sourcesManifestPath=sources_path.as_posix(), sourcesManifestSha256=sha(sources),
        entryModule="tools.witness", entryCallable="run")
    fixture_manifest = root / "bootstrap.json"
    results = []

    def invoke(case, expected_error=None, changes=None, wrong_manifest_hash=False, exception="RuntimeError", flags=("-I", "-S", "-B")):
        raw = encode(dict(manifest, **(changes or {})))
        fixture_manifest.write_bytes(raw)
        command = [str(SIGNER_PYTHON), *flags, "-c", entry, str(bootstrap_copy), bootstrap_sha,
                   str(fixture_manifest), "0" * 64 if wrong_manifest_hash else sha(raw)]
        run = subprocess.run(command, cwd=root, capture_output=True, timeout=20)
        if expected_error is None:
            require(run.returncode == 0 and not run.stderr,
                    f"{case}: {run.stderr.decode(errors='replace')}")
            proof = json.loads(run.stdout)
            require(proof == dict(runtime=PYTHON_SHA, isolated=True, verifiedSources=3), case)
        else:
            last_line = run.stderr.decode(errors="replace").strip().splitlines()[-1:]
            require(run.returncode != 0 and not run.stdout
                    and last_line == [f"{exception}: {expected_error}"], f"{case}: {last_line}")
        results.append(dict(case=case, witnessEntered=expected_error is None, expectedError=expected_error))

    invoke("replacementPin")
    invoke("stalePath", "BOOTSTRAP_RUNTIME", {"pythonExecutable": original["pythonExecutable"]})
    invoke("staleDigest", "BOOTSTRAP_PIN_MISMATCH", {"pythonExecutableSha256": original["pythonExecutableSha256"]})
    invoke("wrongVersion", "BOOTSTRAP_RUNTIME", {"pythonVersion": sys.version + " modified"})
    invoke("changedManifest", "BOOTSTRAP_PIN_MISMATCH", wrong_manifest_hash=True)
    invoke("missingIsolationSwitch", "BOOTSTRAP_ISOLATION", flags=("-I", "-S"))
    witness.write_bytes(b"#" + WITNESS[1:])
    invoke("changedWitness", "SOURCE_HASH", exception="_dsg_pinned_source_loader.VerificationError")
    witness.write_bytes(WITNESS)
    alias = root / "witness-hardlink.py"
    os.link(witness, alias)
    try:
        invoke("linkedWitness", "SOURCE_NOT_PRIVATE_FILE", exception="_dsg_pinned_source_loader.VerificationError")
    finally:
        alias.unlink()
    invoke("replacementPinRechecked")
    return dict(schema="BKL046_API_PROBE_R4_PYTHON_RUNTIME_FIXTURE_V1", cases=results,
                pythonSha256=PYTHON_SHA, bootstrapSha256=bootstrap_sha, loaderSha256=original["loaderSha256"],
                literalEntrySha256=original["entrySha256"], descriptorSha256=DESCRIPTOR_SHA,
                gateAccessed=False, admissionRequested=False, pixInsightStarted=False)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="DSG-r4-python-", dir=Path(__file__).parent) as scratch:
        print(json.dumps(test(Path(scratch).resolve()), sort_keys=True, indent=2))