"""Qualify the pinned R17 prepare provider on isolated physical NTFS storage."""

import hashlib
import json
import os
from pathlib import Path
import stat
import sys
import tempfile
import types

WORK = Path("O:/dsg-shared-runtime-v3")
CANDIDATE = WORK / "calibration-api-probe-integration-20261117-r1/vm-dsg-shared-candidata-python-r17-20261207"
PREFIX = "tools.scientific_transients"
DESCRIPTORS = {
    "8cafd774c62849b2f9c3193f1f82c98b": "a1885284b7510e1811a30b5558b109d5e061ab01b7733d867ba933c744afb471",
    "82b3a29786968f86f95bbc2a6305ea30": "6f384f21cca02d8c41455662f919c28c8eb7e6f79867ce084a8003cfc5a5e9fd",
}
RUNTIME = Path("C:/Program Files/DSG-MARS-v12-Signer/python/python.exe")
RUNTIME_SHA = "c42d93504af87179011bdf7cbd81a1fd1e834ce8df36e49e34f12148e32c368d"
PIN_KEYS = ("name", "path", "sha256", "byteLength")


def need(condition, reason):
    if not condition:
        raise RuntimeError(reason)


def checksum(raw):
    return hashlib.sha256(raw).hexdigest()


def read(path, digest, length=None):
    raw = Path(path).read_bytes()
    need(checksum(raw) == digest and (length is None or len(raw) == length), str(path))
    return raw


def verified_module(rows, name):
    key = PREFIX + "." + name
    path = (CANDIDATE / "project/tools/scientific_transients" / (name + ".py")).as_posix()
    row = rows[path]
    raw = read(path, row["sha256"], row["byteLength"])
    module = types.ModuleType(key)
    module.__file__ = path
    sys.modules[key] = module
    exec(compile(raw, path, "exec", dont_inherit=True), module.__dict__)
    return module


def reject(operation, exception_type, detail=None):
    try:
        operation()
    except exception_type as error:
        if detail is not None:
            need(str(error) == detail, str(error))
        return error
    raise RuntimeError("Unexpected success")


def positive(scope, root, make_provider, guard, source_rows):
    provider = make_provider(root)
    prepared = provider.prepare_once(scope, provider.budget)
    expected = {"claim.json", "entry.js", "source-index.json"}
    expected.update(f"source-{i:04d}.bin" for i in range(len(source_rows)))
    need({p.name for p in root.iterdir()} == expected, "Unexpected preparation files")
    need(set(provider.store.records) == expected, "Unexpected stored record set")
    need(all(row["state"] == "WRITE_FSYNC_READBACK_COMPLETED" for row in provider.store.partial_writes), "Incomplete writes")
    provider.store.verify_created()
    entry = (root / "entry.js").read_bytes()
    pin = prepared["entryPin"]
    need(checksum(entry) == pin["sha256"] and len(entry) == pin["byteLength"] and Path(pin["path"]) == root / "entry.js", "Entry pin")
    need(root.as_posix().encode() in entry and scope["sessionNonce"].encode() in entry, "Entry scope")
    index = json.loads((root / "source-index.json").read_bytes())
    need(index == source_rows == prepared["sourceProof"]["sourceRows"], "Source index")
    for i, row in enumerate(index):
        need((root / f"source-{i:04d}.bin").read_bytes() == guard.raw(row["name"]), "Source bytes")
    claim = json.loads((root / "claim.json").read_bytes())
    need(claim["binding"] == scope and claim["nativeAdmissionGranted"] is False
         and claim["retryAuthorized"] is False and prepared["sourceProof"]["nativeAdmissionGranted"] is False, "Claim flags")
    need(len(prepared["lockRows"]) == len(index) + 2, "Lock rows")

    entry_path = root / "entry.js"
    prior = entry_path.stat()
    os.utime(entry_path, ns=(prior.st_atime_ns, prior.st_mtime_ns + 10_000_000))
    need(entry_path.stat().st_mtime_ns != prior.st_mtime_ns and entry_path.read_bytes() == entry, "Metadata mutation")
    failure = reject(provider.store.verify_created, ValueError, "API_PROBE_STORE_CREATED_RECORD_CHANGED")
    os.utime(entry_path, ns=(prior.st_atime_ns, prior.st_mtime_ns))
    reject(provider.store.verify_created, ValueError, "API_PROBE_STORE_ACTOR_OR_STICKY_FAILURE")
    need(provider.store.first_error is failure, "Original failure replaced")
    reject(lambda: provider.prepare_once(scope, provider.budget), ValueError, "API_PROBE_PROVIDERS_ORIGINAL_BUDGET_OR_PREPARE_CONSUMED")
    need({p.name for p in root.iterdir()} == expected and entry_path.read_bytes() == entry, "Repeat overwrote output")
    return dict(preparedFiles=len(expected), lockRows=len(prepared["lockRows"]),
                metadataOnlyChangeRejected=True, restoredMetadataStillRejected=True,
                secondPrepareRejected=True)


def exercise(descriptor, folder, loaded, reader):
    pins, guards, binder, evidence, storage, providers, store, entry = loaded
    scope = descriptor["scope"]
    plan = descriptor["plan"]
    need(plan["sha256"] == scope["planSha256"], "Plan disconnected")
    additional = [r for r in pins.ADDITIONAL_SOURCE_ROWS if r["name"] == "evidence:archive" or r["name"].startswith("native:")]
    source_rows = [{key: row[key] for key in PIN_KEYS} for row in pins.PRIMITIVE_ROWS + additional]
    source_rows.append(dict(name="operation-plan", **{k: plan[k] for k in PIN_KEYS[1:]}))
    guard = guards.SourceGuard(reader, source_rows)
    primitives = binder.make_primitives(guard, pins.PRIMITIVE_ROWS)
    tools = evidence.make_evidence_tools(guard, primitives)
    sources = [dict(role=row["role"], raw=guard.raw("native:" + row["role"]), sha256=row["sha256"])
               for row in pins.NATIVE_SOURCES]
    archive = folder / "archive"
    archive.mkdir()
    archive_binding = storage.ArchiveDirectoryBinding.capture(archive, storage.DEVICE)
    providers.A = archive
    admissions = []

    def fixture_admission(stage, seen_scope):
        need(seen_scope == scope, "Fixture scope")
        admissions.append(stage)

    def forbidden(*args, **kwargs):
        raise AssertionError("Native or UI callback reached")

    callbacks = {name: forbidden for name in providers.CALLBACKS}
    callbacks["verify_admission"] = fixture_admission

    def make_provider(root):
        return providers.ProbeProviders(
            scope, budget=primitives.exports["LiveScopedNativeBudget"](3600),
            source_guard=guard, source_rows=source_rows, primitives=primitives, evidence_tools=tools,
            store_class=store.ProbeEvidenceStore, entry_builder=entry.render_entry,
            receipt_validator=forbidden, sources=sources, root=root, executable_pin=pins.PI_IMAGE_PIN,
            callbacks=callbacks, archive_binding=archive_binding)

    successful, directory_case, slot_case = [folder / label for label in ("success", "directory-collision", "slot-collision")]
    for case in (successful, directory_case, slot_case):
        case.mkdir()
    root = successful / scope["operationRef"]
    result = positive(scope, root, make_provider, guard, source_rows)

    occupied = directory_case / scope["operationRef"]
    occupied.mkdir()
    marker = occupied / "marker.txt"
    marker.write_bytes(b"existing directory")
    provider = make_provider(occupied)
    reject(lambda: provider.prepare_once(scope, provider.budget), FileExistsError)
    reject(lambda: provider.prepare_once(scope, provider.budget), ValueError, "API_PROBE_PROVIDERS_ACTOR_OR_STICKY_FAILURE")
    need([p.name for p in occupied.iterdir()] == ["marker.txt"] and marker.read_bytes() == b"existing directory", "Directory collision mutated")

    slot_root = slot_case / scope["operationRef"]
    slot_store = store.ProbeEvidenceStore(primitives, tools, lambda: None)
    slot_store.claim_once(slot_root.as_posix(), scope)
    slot = slot_root / "entry.js"
    with slot.open("xb") as file:
        file.write(b"existing slot")
    error = reject(lambda: slot_store.create_once("entry.js", b"replacement"),
                   primitives.exports["OwnedOperationFailure"])
    reject(lambda: slot_store.create_once("fresh.txt", b"retry"), ValueError, "API_PROBE_STORE_ACTOR_OR_STICKY_FAILURE")
    need(slot_store.first_error is error and slot.read_bytes() == b"existing slot"
         and not (slot_root / "fresh.txt").exists()
         and slot_store.partial_writes[-1]["state"] == "WRITE_ATTEMPTED", "Slot collision mutated")

    need("PROVIDER_PREPARE" in admissions and "STORE" in admissions and not any(archive.iterdir()), "Fixture stages")
    return dict(operation=scope["operationRef"], sourceRows=len(source_rows), directoryCollisionRejected=True,
                slotCollisionRejected=True, collisionRetryRejected=True, **result)


def main():
    need(Path(sys.executable) == RUNTIME and os.environ.get("COMPUTERNAME", "").casefold() == "dsg-shared", "Wrong host or runtime")
    read(RUNTIME, RUNTIME_SHA)
    ds = [json.loads(read(CANDIDATE / f"candidate-descriptor-{operation}.json", digest))
          for operation, digest in DESCRIPTORS.items()]
    need(ds[0]["rows"] == ds[1]["rows"], "Distinct static closures")
    rows = {row["path"]: row for row in ds[0]["rows"]}
    for name in ("tools", PREFIX):
        module = types.ModuleType(name)
        module.__path__ = []
        sys.modules[name] = module
    sys.modules["scope"] = verified_module(rows, "probe_legacy_scope")
    try:
        reader = verified_module(rows, "probe_legacy_reader")
    finally:
        del sys.modules["scope"]
    names = ("probe_runtime_pins", "probe_source_guard", "primitive_binding", "evidence_binding",
             "probe_storage_custody", "probe_providers", "probe_evidence", "probe_entry")
    loaded = tuple(verified_module(rows, name) for name in names)
    storage = loaded[4]
    storage.directory_identity(WORK, storage.DEVICE)
    production = [WORK / "native-api-probe-operations" / operation for operation in DESCRIPTORS]
    need(all(not p.exists() for p in production), "Production operation folder exists")
    with tempfile.TemporaryDirectory(prefix="BKL046-prepare-scratch-", dir=WORK) as name:
        base = Path(name)
        need(base.resolve().parent == WORK.resolve() and
             not base.lstat().st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT, "Scratch containment")
        results = []
        for i, descriptor in enumerate(ds):
            folder = base / f"descriptor-{i}"
            folder.mkdir()
            results.append(exercise(descriptor, folder, loaded, reader))
    need(not base.exists() and all(not p.exists() for p in production), "Fixture cleanup or production operation folder")
    print(json.dumps(dict(schema="BKL046_API_PROBE_R4_PREPARE_PROVIDER_NTFS_V1", results=results,
                          canonicalRegistryAccesses=0, fullBridgePrepareSent=False,
                          fixtureAdmissionCallback=True, nativeAdmissionRequested=False,
                          pixInsightStarted=False, scientificAcceptance=False,
                          runtimeSha256=RUNTIME_SHA, descriptorSha256=DESCRIPTORS,
                          storageDevice=str(storage.DEVICE)), sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
