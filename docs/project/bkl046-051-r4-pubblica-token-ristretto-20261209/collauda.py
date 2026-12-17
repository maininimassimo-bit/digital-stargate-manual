"""Exercise the actual R4 publisher under a separate restricted fixture role."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
from hashlib import sha256
import ctypes
import json
from pathlib import Path
import runpy
import tempfile
import uuid


HERE = Path(__file__).resolve().parent
WORKSPACE = HERE.parent
EARLIER = WORKSPACE / "BKL046-051-R4-Isolamento-Scrittore-Replica-20261209/collauda.py"
EARLIER_SHA = "d8a58547e673bbfb34ffac1b734f7949ed8ab723b5fa3498a6356af0c803bc56"


def main():
    if sha256(EARLIER.read_bytes()).hexdigest() != EARLIER_SHA:
        raise ValueError("Frozen isolation fixture differs")
    inputs = runpy.run_path(str(EARLIER))
    load = inputs["pinned"]
    acl = load(inputs["ACL"], "a8f8035a223cdcf9fdc84d824dbb500f0d647ae9d365f710d953d11adf4408ce")
    guard = load(inputs["CUSTODY"], "b01b34f8dd853d7cba6da10d595618ee98fa9f98d77d7bb53d8d3a8f496a67dd")
    publisher = load(inputs["PUBLISH"], "c9a58412dc6a74005c6959d712d93aea9bcb8ada30b96371d3119cc0572e07bf")["publish_one"]
    if not acl["unprivileged"]():
        raise ValueError("Fixture setup must use the ordinary token")
    if "R4".encode("utf-16-le") != b"R\x004\x00":
        raise ValueError("Unexpected filename codec")
    owner = acl["owner_sid"]()
    unique = 10000 + (uuid.uuid4().int % 10**8)*2
    writer, reader = (f"S-1-5-21-18533652-32417123-44882915-{unique+offset}" for offset in range(2))
    observer = guard["load_observer"]()
    types, binding, _, _ = observer["inputs"]()
    api = types["WindowsFiles"]()
    admin_observed = []
    summaries = []

    with tempfile.TemporaryDirectory(prefix="replica-r4-token-", dir=HERE) as name:
        base = Path(name)
        root = base / "coordination-replica"
        root.mkdir()
        state = root / "state"
        state.mkdir()
        (state / "host.lock").touch()
        archive = base / "archive"
        archive.mkdir()
        nested = root / "client-replica"
        nested.mkdir()
        previous, candidate = b"fixture old descriptor", b"fixture new descriptor"
        targets = (root / "CURRENT.json", nested / "candidate.json")
        for path in targets:
            path.write_bytes(previous)
        for directory in (root, nested):
            acl["protect"](directory, owner, writer, reader, (inputs["MODIFY"], inputs["READ"]), inherit=True)
        for path in targets:
            acl["protect"](path, owner, writer, reader, (inputs["MODIFY"], inputs["READ"]))
        chain, lock_identity = binding["identity_fields"](api, state, types)
        with api.directory(archive) as directory:
            archive_identity = api.identity(directory)

        def client_observation(path):
            with acl["role"](reader):
                observed = [inputs["probe"](acl, path, right) for right in (1, 2, 0x10000, 0x40000)]
                observed.extend(inputs["probe"](acl, path.parent, right) for right in (1, 2, 64, 0x40000))
            if observed != [0, 5, 5, 5, 0, 5, 5, 5]:
                raise ValueError(f"Unexpected client access: {observed}")
            return observed

        with guard["custody"](observer, types, state, chain, lock_identity, archive, archive_identity),                 ThreadPoolExecutor(max_workers=1) as pool, ExitStack() as retained:
            anchors = {directory: guard["hold_directories"](api, types, retained, directory)
                       for directory in (root, nested)}
            expected_ids = {directory: tuple(map(api.identity, handles)) for directory, handles in anchors.items()}

            def retained_directories(actual_api, actual_types, _new_stack, path):
                if actual_api is not api or actual_types is not types or path not in anchors:
                    raise ValueError("Directory falls outside the retained fixture")
                handles = anchors[path]
                if tuple(map(api.identity, handles)) != expected_ids[path]:
                    raise ValueError("Retained ancestor identity changed")
                return handles

            for path in targets:
                post = []

                def authorize(_step):
                    # Token impersonation is thread-local. The independent reader
                    # check never switches the publishing thread's token.
                    post.append(pool.submit(client_observation, path).result())
                    if not acl["is_restricted"](writer_token):
                        raise ValueError("Publication thread is no longer restricted")
                    return True

                def publish(hold):
                    return publisher(api=api, types=types, hold_directories=hold,
                        observe_artifact=observer["artifact"], root=root, root_identity=chain[-2],
                        step={"id": path.relative_to(root).as_posix(), "before": sha256(previous).hexdigest(),
                              "after": sha256(candidate).hexdigest()},
                        raw=candidate, authorize=authorize)

                direct_error = None
                with acl["role"](writer):
                    writer_token = acl["w"].HANDLE()
                    acl["must"](acl["open_thread_token"](acl["current_thread"](), 8, True, ctypes.byref(writer_token)))
                    try:
                        try:
                            read_identity = publish(guard["hold_directories"])
                        except OSError as error:
                            if error.winerror != 5 or post:
                                raise
                            direct_error = error.winerror
                            read_identity = publish(retained_directories)
                    finally:
                        acl["must"](acl["close"](writer_token))
                if len(post) != 2:
                    raise ValueError("Publication custody callbacks incomplete")
                with api.reader(path) as (opened, stream):
                    if api.identity(opened) != read_identity or stream.read() != candidate:
                        raise ValueError("Replacement readback differs")
                admin_observed.append(pool.submit(client_observation, path).result())
                summaries.append({"leaf": path.relative_to(root).as_posix(),
                    "directAncestorOpenError": direct_error, "usedRetainedAncestors": direct_error is not None,
                    "clientChecksDuringPublication": post, "clientChecksAfterPublication": admin_observed[-1],
                    "readbackMatched": True})
    return {"schema": "BKL046_051_R4_PUBLICATION_RESTRICTED_WRITER_FIXTURE_V1",
            "host": "DSG-SHARED", "restrictedWriterActualReplacements": len(summaries), "cases": summaries,
            "productionSecurityQualified": False, "canonicalWritten": False, "admissionRequested": False}


if __name__ == "__main__":
    print(json.dumps(main(), sort_keys=True))