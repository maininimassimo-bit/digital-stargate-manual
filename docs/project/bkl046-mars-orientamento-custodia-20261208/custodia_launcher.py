"""Retain the signed manifest and every listed launcher file during handoff."""
from contextlib import ExitStack, contextmanager
from hashlib import sha256
import json
from pathlib import Path, PurePosixPath
import os

from avvia_sonda import ProbeFiles
from conferma import PIN, require
from fonte_r4 import from_pairs, identity, open_record, record_identity


@contextmanager
def hold_launcher(root, manifest_name, manifest_sha256, schema, required_members):
    root = Path(root)
    require(root.is_absolute() and root.resolve(strict=True) == root and
            Path(manifest_name).name == manifest_name and PIN.fullmatch(manifest_sha256),
            "ZTF_LAUNCHER_CUSTODY_ROOT")
    manifest = root / manifest_name
    directories = {path: identity(path, directory=True) for path in (root, *root.parents)}

    def guard():
        require(all(identity(path, directory=True) == expected
                    for path, expected in directories.items()), "ZTF_LAUNCHER_CUSTODY_DIRECTORY")

    with ExitStack() as stack:
        before = identity(manifest)
        stream = stack.enter_context(open_record(manifest))
        raw = stream.read(1024 * 1024 + 1)
        require(len(raw) <= 1024 * 1024 and sha256(raw).hexdigest() == manifest_sha256 and
                record_identity(os.fstat(stream.fileno())) == before == identity(manifest),
                "ZTF_LAUNCHER_CUSTODY_MANIFEST")
        body = json.loads(raw, object_pairs_hook=from_pairs)
        require(type(body) is dict and body.get("schema") == schema and
                type(body.get("files")) is list and body["files"],
                "ZTF_LAUNCHER_CUSTODY_SCHEMA")
        held = stack.enter_context(ProbeFiles(root, guard))
        seen = set()
        for row in body["files"]:
            require(type(row) is dict and set(row) == {"file", "sha256", "bytes"} and
                    type(row["file"]) is str and type(row["bytes"]) is int and
                    isinstance(row["sha256"], str) and PIN.fullmatch(row["sha256"]),
                    "ZTF_LAUNCHER_CUSTODY_MEMBER")
            rel = PurePosixPath(row["file"])
            require(rel.parts and not rel.is_absolute() and rel.as_posix() == row["file"] and
                    all(bit not in (".", "..") and bit[-1] not in " ." and
                        not any(c in bit for c in '\\:<>|?*"') for bit in rel.parts),
                    "ZTF_LAUNCHER_CUSTODY_PATH")
            key = rel.as_posix().casefold()
            require(key not in seen and key != manifest_name.casefold(),
                    "ZTF_LAUNCHER_CUSTODY_DUPLICATE")
            path = root.joinpath(*rel.parts)
            for parent in path.parents:
                if parent in directories:
                    break
                directories[parent] = identity(parent, directory=True)
            held.hold(path, row["bytes"], row["sha256"])
            seen.add(key)
        require(all(name.casefold() in seen for name in required_members),
                "ZTF_LAUNCHER_CUSTODY_MISSING")

        def confirm():
            held.verify()
            require(record_identity(os.fstat(stream.fileno())) == before == identity(manifest),
                    "ZTF_LAUNCHER_CUSTODY_MANIFEST_DRIFT")
            return True

        confirm()
        yield confirm
