from hashlib import sha256
from pathlib import Path
from types import ModuleType
import json
import os
import secrets
import sys

ROOT = Path(__file__).resolve().parent


def load(row, name):
    filename = ROOT / row["path"]
    raw = filename.read_bytes()
    assert sha256(raw).hexdigest() == row["sha256"], filename
    module = ModuleType(name)
    module.__file__ = str(filename)
    sys.modules[name] = module
    exec(compile(raw, str(filename), "exec"), module.__dict__)
    return module


def run(name, launch, stable, source_raw, verify_runtime):
    folder = Path("O:/") / ("BKL046-Drizzle-pipe-smoke-launcher-test-" + secrets.token_hex(10))
    folder.mkdir()
    (folder / "temp").mkdir()
    (folder / launch.SOURCE).write_bytes(source_raw)
    expected = dict(operation=launch.OPERATION, subjectSha256="a" * 64, descriptorSha256="b" * 64,
                    sourceSha256=sha256(source_raw).hexdigest(), parentPid=os.getpid(),
                    parentCreationFiletime="134398481352154997",
                    reservation="17d2152d-42ec-4628-a4e9-2a0c4b563cda")
    leases = 0
    calls = 0

    def review():
        return dict(operation=launch.OPERATION, subjectSha256=expected["subjectSha256"],
                    arbApproved=name != "without-arb", rqApproved=name != "without-rq",
                    deploymentAuthenticated=name != "without-deployment")

    def lease():
        nonlocal leases
        leases += 1
        return dict(reservation=expected["reservation"], operation=launch.OPERATION,
                    parentPid=os.getpid(), parentCreationFiletime=expected["parentCreationFiletime"],
                    canonicalR4=name != "noncanonical-lease" and not (name == "lease-changed" and leases > 1))

    def memory():
        return dict(availablePhysicalBytes=10 * 1024**3,
                    availableCommitBytes=(11 if name == "low-commit" else 13) * 1024**3)

    def create(command, **kwargs):
        nonlocal calls
        calls += 1
        assert command == launch.argv_for(launch.PIX,folder/launch.SOURCE)
        assert kwargs["cwd"] == folder and (folder/"launch-intent.json").is_file()
        assert kwargs["stdout"].name.endswith("native-stdout.log")
        return "test-only-child"

    def invoke():
        return launch.start_owned_layout(folder, expected, observe_review=review, observe_lease=lease,
            read_stable=stable, verify_runtime=verify_runtime, precreate=memory,
            observe_pixinsight=lambda: [1] if name == "existing-instance" else [], flight=create)

    try:
        result = invoke()
    except ValueError as error:
        assert name != "success" and calls == 0
        return str(error)
    assert result == "test-only-child" and calls == 1 and name == "success"
    try:
        invoke()
    except FileExistsError:
        assert calls == 1
    else:
        raise AssertionError("retry accepted")
    return "one supervised creation on the fixture seam"


def main():
    report_dir = Path(sys.argv[1])
    spec = json.loads((ROOT/"protocollo.json").read_bytes())
    pins = spec["pins"]
    load(pins["binding"],"binding")
    collector=load(pins["collector"],"collector")
    launch=load(pins["launcher"],"launcher")
    source=Path(spec["source"]["path"]).read_bytes()
    assert sha256(source).hexdigest()==spec["source"]["sha256"]

    def verify_runtime():
        return all(sha256(Path(path).read_bytes()).hexdigest()==pin for path,pin in spec["runtime"].items())

    assert verify_runtime()
    names=("success","without-arb","without-rq","without-deployment","noncanonical-lease",
           "lease-changed","existing-instance","low-commit")
    results={name:run(name,launch,collector.read_stable,source,verify_runtime) for name in names}
    report=dict(schema="BKL046_DRIZZLE_NATIVE_CREATE_BOUNDARY_V1",scenarios=results,installedPinsVerified=True,
                spawnSubstituted=True,admissionRequested=False,canonicalRegistryAccessed=False,
                nativeExecutions=0,scientificClosures=0)
    report_dir.mkdir()
    (report_dir/"riepilogo.json").write_text(json.dumps(report,sort_keys=True)+"\n",encoding="utf-8")
    print(json.dumps(report,sort_keys=True))


if __name__ == "__main__":
    main()
