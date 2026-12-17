"""Audit the read-only local coordinator and storage identities used before prepare."""

from hashlib import sha256
import json
from pathlib import Path
import sys
import types


ROOT = Path("O:/dsg-shared-runtime-v3/calibration-api-probe-integration-20261117-r1/"
            "vm-dsg-shared-candidata-python-r17-20261207")
COMMON = Path("K:/DigitalStarGate/pixinsight-coordination-20261114-r1")
DESCRIPTORS = {
    "8cafd774c62849b2f9c3193f1f82c98b": "a1885284b7510e1811a30b5558b109d5e061ab01b7733d867ba933c744afb471",
    "82b3a29786968f86f95bbc2a6305ea30": "6f384f21cca02d8c41455662f919c28c8eb7e6f79867ce084a8003cfc5a5e9fd",
}


def need(condition, reason):
    if not condition:
        raise RuntimeError(reason)


def checksum(raw):
    return sha256(raw).hexdigest()


def read(path, digest, length=None):
    raw = Path(path).read_bytes()
    need(checksum(raw) == digest and (length is None or len(raw) == length), str(path))
    return raw


def verified_module(rows, name):
    key = "tools.scientific_transients." + name
    path = (ROOT / "project/tools/scientific_transients" / (name + ".py")).as_posix()
    row = rows[path]
    raw = read(path, row["sha256"], row["byteLength"])
    module = types.ModuleType(key)
    sys.modules[key] = module
    try:
        exec(compile(raw, path, "exec", dont_inherit=True), module.__dict__)
    except BaseException:
        del sys.modules[key]
        raise
    return module


def refuses(operation, expected):
    try:
        operation()
    except ValueError as error:
        need(str(error) == "API_PROBE_OWN_ADMISSION_" + expected, str(error))
        return expected
    raise RuntimeError("Unexpected success: " + expected)


def main():
    descriptors = [json.loads(read(ROOT / f"candidate-descriptor-{operation}.json", digest))
                   for operation, digest in DESCRIPTORS.items()]
    need(descriptors[0]["rows"] == descriptors[1]["rows"], "Distinct static closures")
    rows = {row["path"]: row for row in descriptors[0]["rows"]}
    verify = verified_module(rows, "probe_own_admission")
    storage = verified_module(rows, "probe_storage_custody")
    read_common = verify.read_local_coordinator_file
    files = ("coordinator.py", "original-parent-adapter.cjs", "MANIFEST-R4.json", "ARB-R4.md", "RQ-R4.md")
    results = {}
    for name in files:
        path = COMMON / name
        row = rows[path.as_posix()]
        actual = read_common(path, COMMON, limit=1048576, source_pin=row)
        need(checksum(actual) == row["sha256"] and len(actual) == row["byteLength"], name)
        results[name] = dict(sha256=checksum(actual), bytes=len(actual))

    coord = COMMON / "coordinator.py"
    source_pin = rows[coord.as_posix()]
    rejections = [
        refuses(lambda: read_common(coord, COMMON, limit=1048576,
                source_pin=dict(source_pin, sha256="0" * 64)), "LOCAL_SOURCE_CHANGED"),
        refuses(lambda: read_common(verify.ROOT / "host.lock", verify.ROOT, limit=4096),
                "OWN_LOCAL_STATE_SLOT"),
        refuses(lambda: read_common(verify.ROOT / "active.json", verify.ROOT, limit=4097),
                "OWN_LOCAL_STATE_SLOT"),
    ]

    # Read directory metadata alone. Do not enumerate state or open a reservation record.
    state_info = verify.ROOT.lstat()
    api = storage.WinDirectories()
    with api.open_directory(verify.ROOT, access=0x80) as handle:
        actual_state_id = api.identity(handle)
    expected_state_id = (14048064587316610943, int.from_bytes(bytes.fromhex("35000000000002000000000000000000"), "little"))
    need(actual_state_id == expected_state_id and not state_info.st_file_attributes & 1024, "State directory identity")
    contract = descriptors[0]["storageContract"]
    storage_data = json.loads(read(contract["path"], contract["sha256"], contract["byteLength"]))
    for label, item in storage_data["pins"].items():
        facts = storage.directory_identity(Path(item["path"]), int(item["device"]))
        recorded = tuple((Path(path), tuple(int(value) for value in metadata)) for path, metadata in item["ancestry"])
        need(facts == recorded, label)
    operation_container = storage.WORK / "native-api-probe-operations"
    chain = storage.directory_identity(operation_container, storage.DEVICE)
    need(len(chain) == 3, "Operation container ancestry")
    for descriptor in descriptors:
        plan = descriptor["plan"]
        need(plan["sha256"] == descriptor["scope"]["planSha256"], "Plan disconnected")
        read(plan["path"], plan["sha256"], plan["byteLength"])
        need(not (operation_container / descriptor["scope"]["operationRef"]).exists(), "Operation output already exists")

    print(json.dumps(dict(schema="BKL046_API_PROBE_R4_PREPARE_READONLY_V1", commonSources=results,
        sourceGuardRejections=rejections, stateDirectoryIdentityVerified=True, stateContentsRead=False,
        operationContainerVerified=True, operationDestinationsAbsent=True, plansVerified=len(descriptors),
        storageRoutesVerified=sorted(storage_data["pins"]), admissionRequested=False, prepareSent=False,
        pixInsightStarted=False), sort_keys=True, indent=2))


if __name__ == "__main__":
    main()