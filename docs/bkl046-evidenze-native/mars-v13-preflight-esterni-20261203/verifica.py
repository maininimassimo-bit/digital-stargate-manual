from collections import Counter
from hashlib import file_digest, sha256
import json
from pathlib import Path, PureWindowsPath
import stat
import sys
import zipfile

ARCHIVE = "e901aa1692944bca6dd24a6f89de1b1e3e015dd908598b3dde828bf4cae8a661"
PART = "BKL046-MARS-roundtrip-qualifica-runtime-v10/"
EXPECTED = {"python": 9450, "fitsDependencies": 3824}
R4 = Path("K:/DigitalStarGate/pixinsight-coordination-20261114-r1/state")
ACTIVE = "dd924326222921e870ff0d2dfeb41d82f353358127f3f5000ea76c7ed24107a9"
ID = "fe07f35f-ab77-430a-87b7-a529f2187768"


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def identity(info):
    return (info.st_dev, info.st_ino, info.st_birthtime_ns, info.st_size, info.st_mtime_ns)


def test_file(row):
    path = Path(row["path"])
    try:
        before = path.lstat()
        if not stat.S_ISREG(before.st_mode) or before.st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT:
            return "unexpectedType", 0
        if before.st_size != row["bytes"]:
            return "sizeMismatch", before.st_nlink
        with path.open("rb") as stream:
            import os
            opened = os.fstat(stream.fileno())
            if identity(opened) != identity(before):
                return "identityChanged", before.st_nlink
            actual = file_digest(stream, "sha256").hexdigest()
            if identity(os.fstat(stream.fileno())) != identity(before):
                return "identityChanged", before.st_nlink
        if identity(path.lstat()) != identity(before):
            return "identityChanged", before.st_nlink
        return ("matches" if actual == row["sha256"] else "hashMismatch"), before.st_nlink
    except FileNotFoundError:
        return "absent", 0
    except OSError:
        return "unreadable", 0


def verify_rows(rows, root=None):
    if len({PureWindowsPath(row["path"]) for row in rows}) != len(rows):
        raise ValueError("Duplicate manifest paths")
    counts, links, failures = Counter(), Counter(), []
    for row in rows:
        path = PureWindowsPath(row["path"])
        if not path.is_absolute() or ".." in path.parts or (root and not path.is_relative_to(root)):
            raise ValueError("Manifest path outside scope")
        status, nlink = test_file(row)
        counts[status] += 1
        if nlink > 1:
            links[str(nlink)] += 1
        if status != "matches":
            failures.append({"file": str(path.relative_to(root)) if root else path.name, "status": status})
    return {"sizeAndSha256": counts, "hardLinkCounts": links, "failures": failures}


def roster():
    return {
        "active": digest(R4 / "active.json"),
        "acquired": digest(R4 / (ID + "-acquired.json")),
        "original": digest(R4 / (ID + "-original.json")),
        "releasedExists": (R4 / (ID + "-released.json")).exists(),
    }


def main(archive, output):
    if digest(archive) != ARCHIVE:
        raise ValueError("MARS v13 archive hash mismatch")
    before = roster()
    if before["active"] != ACTIVE or before["acquired"] != ACTIVE or before["releasedExists"]:
        raise ValueError("Canonical reservation changed from audit scope")
    with zipfile.ZipFile(archive) as z:
        runtime = z.read(PART + "rilettura-2/manifest-runtime.json")
        runtime_pin = sha256(runtime).hexdigest()
        runtime = json.loads(runtime)
        subjects = []
        installed = []
        for sequence in (1, 2):
            prefix = PART + f"piani/avvio-{sequence}/"
            launch_raw = z.read(prefix + "launcher-manifest.json")
            config_raw = z.read(prefix + "python-deployment.json")
            launch = json.loads(launch_raw)
            config = json.loads(config_raw)
            subject = z.read(prefix + "subject.json")
            if (launch["runtimeManifestSha256"] != runtime_pin or
                launch["configurationSha256"] != sha256(config_raw).hexdigest() or
                json.loads(subject)["launcherSha256"] != sha256(launch_raw).hexdigest()):
                raise ValueError("Broken subject chain")
            if installed and installed != launch["installed"]:
                raise ValueError("External file pins differ between subjects")
            installed = launch["installed"]
            root = Path(config["workRoot"])
            row = root.lstat()
            directory = (root.drive.upper() == "O:" and stat.S_ISDIR(row.st_mode) and
                         not row.st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT)
            subjects.append({"sequence": sequence, "subjectSha256": sha256(subject.rstrip(b"\n")).hexdigest(),
                             "workRootPinMatches": directory and
                             list(identity(row)[:3]) == config["storagePin"] and
                             Path(root.anchor).lstat().st_dev == row.st_dev})
        external = {}
        for name, count in EXPECTED.items():
            part = runtime[name]
            if len(part["files"]) != count:
                raise ValueError("Unexpected external inventory")
            external[name] = verify_rows(part["files"], PureWindowsPath(part["root"]))
    after = roster()
    if after != before:
        raise ValueError("Canonical state changed during readback")
    result = {"archiveSha256": ARCHIVE, "runtimeManifestSha256": runtime_pin,
              "subjects": subjects, "installed": verify_rows(installed), "externalRuntime": external,
              "canonicalRecordsMatchBeforeAndAfter": True, "nativeAdmissionRequested": False,
              "runtimeAclVerified": False, "nativeExecutions": 0}
    with output.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(result, stream, indent=2, sort_keys=True)
        stream.write("\n")


if __name__ == "__main__":
    main(*(Path(value) for value in sys.argv[1:]))
