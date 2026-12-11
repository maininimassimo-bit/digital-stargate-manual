"""Exercise R4 publication with separated roles on a throwaway NTFS replica."""
from contextlib import ExitStack
import ctypes
from hashlib import sha256
import json
from pathlib import Path
import runpy
import tempfile
import uuid


HERE = Path(__file__).resolve().parent
WORKSPACE = HERE.parent
ACL = Path(r"O:\BKL046-R18-R2-Custodia-ACL-Token-Ristretti-20261209\collauda.py")
CUSTODY = WORKSPACE / "BKL046-051-R4-Custodia-Archivio-20261209/custodia.py"
PUBLISH = WORKSPACE / "BKL046-051-R4-Pubblica-Per-Handle-20261209/pubblica.py"
MODIFY = 0x1301BF
READ = 0x1200A9


def pinned(path, expected):
    if sha256(path.read_bytes()).hexdigest() != expected:
        raise ValueError(f"Frozen module differs: {path.name}")
    return runpy.run_path(str(path))


def probe(acl, path, mask):
    item = acl["create_file"](str(path), mask, 7, None, 3, 0x02200000, None)
    if item == ctypes.c_void_p(-1).value:
        return ctypes.get_last_error()
    acl["must"](acl["close"](item))
    return 0


def main():
    acl = pinned(ACL, "a8f8035a223cdcf9fdc84d824dbb500f0d647ae9d365f710d953d11adf4408ce")
    guard = pinned(CUSTODY, "b01b34f8dd853d7cba6da10d595618ee98fa9f98d77d7bb53d8d3a8f496a67dd")
    publication = pinned(PUBLISH, "c9a58412dc6a74005c6959d712d93aea9bcb8ada30b96371d3119cc0572e07bf")
    if not acl["unprivileged"]():
        raise ValueError("The fixture requires an ordinary setup identity")
    owner = acl["owner_sid"]()
    unique = uuid.uuid4().int
    sid = "S-1-5-21-18533652-32417123-44882915-"
    publisher, client = (sid + str(10000+(unique % 10**8)*2 + index) for index in range(2))
    observer = guard["load_observer"]()
    types, binding, _, _ = observer["inputs"]()
    api = types["WindowsFiles"]()
    observed = []

    with tempfile.TemporaryDirectory(prefix="replica-r4-isolamento-", dir=HERE) as name:
        base = Path(name)
        root = base / "coordination-replica"
        state = root / "state"
        state.mkdir(parents=True)
        (state / "host.lock").touch()
        archive = base / "archive-replica"
        archive.mkdir()
        target = root / "CURRENT.json"
        previous, candidate = b"fixture old descriptor", b"fixture new descriptor"
        target.write_bytes(previous)
        acl["protect"](root, owner, publisher, client, (MODIFY, READ), inherit=True)
        acl["protect"](target, owner, publisher, client, (MODIFY, READ))
        chain, lock_identity = binding["identity_fields"](api, state, types)
        root_identity = chain[-2]
        with api.directory(archive) as directory:
            archive_identity = api.identity(directory)

        def access(stage):
            with acl["role"](client):
                results = {label: probe(acl, path, mask) for label, path, mask in (
                    ("fileRead", target, 1), ("fileWrite", target, 2), ("fileDelete", target, 0x10000),
                    ("fileDacl", target, 0x40000), ("fileOwner", target, 0x80000),
                    ("dirList", root, 1), ("dirAdd", root, 2), ("dirDeleteChild", root, 64),
                    ("dirDacl", root, 0x40000), ("dirDelete", root, 0x10000),
                )}
            allowed = {"fileRead", "dirList"}
            if any(code != (0 if key in allowed else 5) for key, code in results.items()):
                raise ValueError(f"Client boundary differs: {stage}: {results}")
            observed.append({"stage": stage, "clientWin32": results})

        with guard["custody"](observer, types, state, chain, lock_identity, archive, archive_identity):
            access("before")
            with acl["role"](publisher):
                publisher_checks = {"fileDelete": probe(acl, target, 0x10000),
                                    "dirAdd": probe(acl, root, 2), "fileWrite": probe(acl, target, 2)}
            if any(publisher_checks.values()):
                raise ValueError(f"Publisher role differs: {publisher_checks}")

            def authorize(_step):
                access("custody")
                return True

            identity = publication["publish_one"](
                api=api, types=types, hold_directories=guard["hold_directories"],
                observe_artifact=observer["artifact"], root=root, root_identity=root_identity,
                step={"id": target.name, "before": sha256(previous).hexdigest(),
                      "after": sha256(candidate).hexdigest()},
                raw=candidate, authorize=authorize,
            )
            with api.reader(target) as (opened, stream):
                if api.identity(opened) != identity or stream.read() != candidate:
                    raise ValueError("Replacement readback differs")
            access("after")
            if (state / "active.json").exists():
                raise ValueError("Fixture admission unexpectedly created")
    if [row["stage"] for row in observed] != ["before", "custody", "custody", "after"]:
        raise ValueError("Unexpected authorization sequence")
    return {"schema": "BKL046_051_R4_WRITER_ISOLATION_NTFS_FIXTURE_V1",
            "host": "DSG-SHARED", "writerPermissionProbe": publisher_checks,
            "publicationInvokedByFixtureOwner": True, "separateRestrictedPublisherDidNotPublish": True,
            "clientAccessChecks": observed, "replacementVerifiedByHandle": True,
            "productionSecurityQualified": False, "canonicalWritten": False, "admissionRequested": False}


if __name__ == "__main__":
    print(json.dumps(main(), sort_keys=True))