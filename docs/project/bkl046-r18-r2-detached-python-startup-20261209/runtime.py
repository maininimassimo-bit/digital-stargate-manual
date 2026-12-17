"""Verify the console flag finding using the pinned Python runtime."""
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
    authority = "09324571e8a13e5b62c13966f6925dfb9de8262f7ec7d92fd1b52295fb00430d"
    plan = json.loads(pinned(root / "runtime-protocol.json", authority))
    site = Path("O:/BKL046-R18-R2-Diagnosi-Loader-Ristretto-20261209")
    previous = json.loads(pinned(site / "riscontro.json", plan["loaderReceipt"]))
    prior = json.loads(pinned(root / "riscontro.json", plan["subsystemReceipt"]))
    observed = [row["plain"]["exitCode"] for row in prior["records"] if row["profile"] == "restricted"]
    if observed != [0xC0000142, 37, 37]:
        raise ValueError("Frozen minimal witness comparison differs")
    baseline = site / "diagnostica.py"
    source, ending = pinned(baseline, plan["loaderSource"]).decode().rsplit("\nmain(Path(sys.argv[1]))", 1)
    marker = "0x08000004,None,str(work)"
    if ending.strip() or source.count(marker) != 1:
        raise ValueError("Frozen runtime launch flags boundary differs")
    source = source.replace(marker, "context_flags | 4,None,str(work)")
    scope = dict(__file__=str(baseline), __name__="detached_runtime_probe", context_flags=0x08000000)
    exec(compile(source, str(baseline), "exec"), scope)
    api, impl = scope["api"], scope["impl"]
    manifest = json.loads(scope["verified"](impl["PREVIOUS"] / "runtime.json", impl["PLAN"]["runtimeInventorySha256"]))
    owner = api["owner_sid"]()
    role, spare = ("S-1-5-21-18533652-32417123-44882915-" + str(10000 + secrets.randbelow(1000000000))
                   for _ in range(2))
    if role == spare:
        raise ValueError("Fixture SID collision")
    names = {role, "S-1-1-0", "S-1-5-32-545"}
    exec(compile(impl["CHECKS"], "<namespace probes>", "exec"), api)
    parent = Path(tempfile.gettempdir()).resolve(strict=True)
    records = []
    with tempfile.TemporaryDirectory(prefix="bkl046-detached-runtime-", dir=parent) as tmp:
        work = Path(tmp).resolve(strict=True)
        if work.parent != parent or not work.name.startswith("bkl046-detached-runtime-"):
            raise ValueError("Temporary output root differs")
        runtime = shutil.copytree(impl["INSTALLED"], work / "python")
        impl["verify_runtime"](runtime, manifest)
        unrelated = work / "other-report.txt"
        unrelated.touch(exist_ok=False)
        for directory in (work, runtime):
            api["protect"](directory, owner, role, spare, (0x1200A9, 0x1200A9))
        api["protect"](unrelated, owner, role, spare, (0x1200A9, 0x120116))
        for _, path in impl["enumerate_runtime"](runtime):
            api["protect"](path, owner, role, spare, (0x1200A9, 0x1200A9))
        commands = {
            "systemCmd": (Path(os.environ["SystemRoot"]) / "System32" / "cmd.exe", ["/d", "/c", "exit", "37"]),
            "privatePython": (runtime / "python.exe", ["-I", "-S", "-B", "-c", "import json,ctypes; raise SystemExit(37)"]),
        }
        with scope["restricted"](names) as token:
            for label, flags in (("noWindow", 0x08000000), ("detached", 8)):
                scope["context_flags"] = flags
                checks = scope["check_namespace"](token, names, runtime, unrelated)
                if checks != previous["roleNamespaceChecks"]["priorRoleList"]:
                    raise ValueError("Frozen scratch namespace behavior changed")
                results = {name: scope["process_case"](token, names, exe, args, work, None)
                           for name, (exe, args) in commands.items()}
                records.append(dict(context=label, flags=flags, checks=checks, cases=results))
        impl["verify_runtime"](runtime, manifest)
    result = dict(schema=plan["schema"], protocolSha256=authority, copiedRuntimeFiles=len(manifest["files"]),
                  records=records, productionQualified=False, nativeExecutions=0, signatures=0)
    with output.open("x", encoding="utf-8", newline="\n") as writer:
        json.dump(result, writer, sort_keys=True, indent=2, allow_nan=False)
        writer.write("\n")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
