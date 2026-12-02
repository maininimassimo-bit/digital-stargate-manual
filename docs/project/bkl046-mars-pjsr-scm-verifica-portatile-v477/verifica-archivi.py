from hashlib import file_digest, sha256
import json
from pathlib import Path, PurePosixPath
import sys
from zipfile import ZipFile


ROOT = Path(__file__).parent.parent
ARCHIVES = {
    "BKL046-MARS-PJSR-commissioning-v375.zip": ("f68b14e4a6af018ba135417c558cebe1addbb17bbd2f1d6d36f5b34bb17ccc2c",
                                              "commissioning-manifest.json", "d5081a2b1cc466dac0b5333b7f9923d945f3e42947f97964ef30164e2ace9146", 800, "path"),
    "BKL046-MARS-PJSR-SCM-pacchetto-osservato-v465.zip": ("fbb336d732f488052ede5f5a8f25e0044d0d5e6e8cd3d09a8e637a6a3716cfe9",
                                                      "manifest.json", "5f0235badaeaa3b315b9b5221f02115aa0212a3b202cdd774666ce575f0833b8", 14, "name"),
    "BKL046-MARS-PJSR-SCM-confine-dispatch-v470.zip": ("2bc9ffe4e892b0e18fc9a264f6a0ff16dd06770d4b7c6d022161098e7e7f64ed",)
}


def check(condition, name):
    if not condition:
        raise ValueError(f"Archive verification failed: {name}")


def verify():
    report = {}
    for name, spec in ARCHIVES.items():
        path = ROOT / name
        with path.open("rb") as stream:
            check(file_digest(stream, "sha256").hexdigest() == spec[0], name)
            stream.seek(0)
            with ZipFile(stream) as archive:
                members = archive.namelist()
                check(len(set(members)) == len(members), name)
                keys = [m for m in members if m.startswith("payload/") and not m.endswith("/")]
                if len(spec) > 1:
                    file, pin, count, entry_key = spec[1:]
                    raw = archive.read(file)
                    check(sha256(raw).hexdigest() == pin, file)
                    manifest = json.loads(raw)["files"]
                    check(len(manifest) == count, file)
                    required = set()
                    for row in manifest:
                        relative = PurePosixPath(row[entry_key])
                        check(not relative.is_absolute() and ".." not in relative.parts, str(relative))
                        member = "payload/"+relative.as_posix()
                        info = archive.getinfo(member)
                        check(info.file_size == row["bytes"], member)
                        with archive.open(info) as content:
                            check(file_digest(content, "sha256").hexdigest() == row["sha256"], member)
                        required.add(member)
                    check(len(required) == count and set(keys) == required, file)
                else:
                    check(archive.testzip() is None, name)
        report[name] = {"sha256": spec[0], "zipMembers": len(members), "manifestPayloadVerified": len(keys)}
    return report


if __name__ == "__main__":
    row = {"archives": verify(), "protectedInstallationChanged": False, "servicesStarted": False}
    with Path(sys.argv[1]).open("x", encoding="utf-8", newline="\n") as out:
        json.dump(row, out, sort_keys=True, indent=2)
        out.write("\n")
