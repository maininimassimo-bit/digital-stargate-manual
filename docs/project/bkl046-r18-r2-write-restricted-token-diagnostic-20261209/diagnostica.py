"""Compare loader behavior for ordinary dual checks and write-only checks."""
import ctypes as ct
from hashlib import sha256
import json
import os
from pathlib import Path
import secrets
import shutil
import sys
import tempfile


def pinned(path, digest):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError(f"Hash mismatch: {path.name}")
    return raw


def main(output):
    root = Path(__file__).parent
    authority = "c60205c30935ff158471e9dfe17b1a23e5554f72f7c80185cd5bcb87b6f539a8"
    plan = json.loads(pinned(root / "protocollo.json", authority))
    loader = Path("O:/BKL046-R18-R2-Diagnosi-Loader-Ristretto-20261209")
    source = pinned(loader / "diagnostica.py", plan["loaderSource"]).decode()
    base = json.loads(pinned(loader / "riscontro.json", plan["loaderReceipt"]))
    if sum(row["status"]["exitCode"] == 0xC0000142 for row in base["cases"]) != 8:
        raise ValueError("Frozen failing baseline differs")
    source, ending = source.rsplit("\nmain(Path(sys.argv[1]))", 1)
    if ending.strip():
        raise ValueError("Unexpected baseline entrypoint")
    if source.count("def restricted(names):") != 1 or source.count('api["restrict_token"](token,1,') != 1:
        raise ValueError("Unexpected token adaptation boundary")
    source = source.replace("def restricted(names):", "def restricted(names, flags):").replace(
        'api["restrict_token"](token,1,', 'api["restrict_token"](token,flags,')
    scope = dict(__file__=str(loader / "diagnostica.py"), __name__="token_mode_comparison")
    exec(compile(source, scope["__file__"], "exec"), scope)
    api, impl = scope["api"], scope["impl"]
    exec(compile(impl["CHECKS"], "<namespace probes>", "exec"), api)
    verified = scope["verified"]
    manifest = json.loads(verified(impl["PREVIOUS"] / "runtime.json", impl["PLAN"]["runtimeInventorySha256"]))
    owner = api["owner_sid"]()
    role, spare = ("S-1-5-21-18533652-32417123-44882915-" + str(10000 + secrets.randbelow(1000000000))
                   for _ in range(2))
    if role == spare:
        raise ValueError("Fixture role SID collision")
    names = {role, "S-1-1-0", "S-1-5-32-545"}
    parent = Path(tempfile.gettempdir()).resolve(strict=True)
    records = []
    with tempfile.TemporaryDirectory(prefix="bkl046-token-write-mode-", dir=parent) as tmp:
        work = Path(tmp).resolve(strict=True)
        if work.parent != parent or not work.name.startswith("bkl046-token-write-mode-"):
            raise ValueError("Temporary output root differs")
        runtime = shutil.copytree(impl["INSTALLED"], work / "python")
        impl["verify_runtime"](runtime, manifest)
        foreign = work / "owner-read-fixture.txt"
        foreign.touch(exist_ok=False)
        for directory in (work, runtime):
            api["protect"](directory, owner, role, spare, (0x1200A9, 0x1200A9))
        api["protect"](foreign, owner, role, spare, (0x100000, 0x100000))
        for _, path in impl["enumerate_runtime"](runtime):
            api["protect"](path, owner, role, spare, (0x1200A9, 0x1200A9))
        commands = {
            "systemCmd": (Path(os.environ["SystemRoot"]) / "System32" / "cmd.exe", ["/d", "/c", "exit", "37"]),
            "privatePython": (runtime / "python.exe", ["-I", "-S", "-B", "-c", "import json,ctypes; raise SystemExit(37)"]),
        }
        def probe_namespace(runtime, foreign):
            result = fixed_namespace(runtime, foreign)
            result["readOwnerOnlyFile"] = api["probe"](foreign, 0x80000000)
            return result
        fixed_namespace = api["test_namespace"]
        api["test_namespace"] = probe_namespace
        # Run the no-restricting-SID control last because it may create new scratch entries.
        for mode in plan["modes"][1:] + plan["modes"][:1]:
            required = names if mode["roleList"] else set()
            with scope["restricted"](required, mode["flags"]) as token:
                cases = {name: scope["process_case"](token, required, exe, args, work, None)
                         for name, (exe, args) in commands.items()}
                permissions = scope["check_namespace"](token, required, runtime, foreign) if required else {}
            records.append(dict(profile=mode["name"], flags=mode["flags"], cases=cases, namespace=permissions))
        strict, writes, baseline = records
        if not all(item["probeReached"] for item in baseline["cases"].values()) \
                or not all(item.get("exitCode") == 0xC0000142 for item in strict["cases"].values()):
            raise ValueError("Expected controls were not reproduced")
        if strict["namespace"]["readOwnerOnlyFile"] != 5:
            raise ValueError("Role-excluded read did not fail in strict baseline")
        read_checks = {"readExe", "readExecuteExe", "readStdlib", "readOwnerOnlyFile"}
        for record in (strict, writes):
            record["grantedModificationChecks"] = sorted(key for key, code in record["namespace"].items()
                                                        if key not in read_checks and code == 0)
        if strict["grantedModificationChecks"]:
            raise ValueError("Strict profile differs from its frozen namespace baseline")
        for path, metadata in manifest["files"].items():
            if len(verified(runtime / path, metadata["sha256"])) != metadata["bytes"]:
                raise ValueError("Scratch pinned-runtime file bytes differ")
        entries = [p.relative_to(runtime).as_posix() for p in runtime.rglob("fixture-new-*")]
        extras = sorted(entries)
        if not set(extras) <= {"fixture-new-root.txt", "Lib/fixture-new-lib.txt",
                              "DLLs/fixture-new-dlls.txt", "Lib/fixture-new-folder"}:
            raise ValueError("Unexpected witness artifacts")
    report = dict(schema=plan["schema"], protocolSha256=authority, modes=records, scratchProbeCreations=extras,
                  productionQualified=False, scmQualified=False, nativeExecutions=0, signatures=0)
    with output.open("x", encoding="utf-8", newline="\n") as writer:
        json.dump(report, writer, sort_keys=True, indent=2, allow_nan=False)
        writer.write("\n")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
