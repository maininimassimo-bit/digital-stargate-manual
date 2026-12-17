"""One-shot native child creation for the reviewed Drizzle layout-only launcher."""
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess


PIX = Path("C:/Program Files/PixInsight/bin/PixInsight.exe")
OPERATION = "BKL046_DRIZZLE_LAYOUT_DSG_SHARED_001"
SOURCE = "drizzle-layout.js"
HEX = re.compile(r"[a-f0-9]{64}")


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def digest(raw):
    return sha256(raw).hexdigest()


def argv_for(executable, source):
    return [str(executable), "-n", "--automation-mode", "--no-startup-scripts",
            "--no-startup-check-updates", "-r=" + str(source)]


def start_owned_layout(directory, expected, *, observe_review, observe_lease, read_stable,
                       verify_runtime, precreate, observe_pixinsight, flight=None):
    """Entry for the original parent. Return the owned Popen handle and never retry."""
    expected = dict(expected)
    require(directory.is_absolute() and directory.resolve(strict=True) == directory
            and directory.parent == Path("O:/")
            and re.fullmatch(r"BKL046-Drizzle-pipe-smoke-[A-Za-z0-9-]+", directory.name),
            "native launch outside private layout directory")
    require(expected["operation"] == OPERATION and all(
        HEX.fullmatch(expected[key]) for key in ("subjectSha256", "descriptorSha256", "sourceSha256")),
            "native launch subject invalid")
    require(type(expected["parentPid"]) is int and expected["parentPid"] == os.getpid(),
            "not the original process")
    review = observe_review()
    require(review["subjectSha256"] == expected["subjectSha256"]
            and review["operation"] == OPERATION and review["arbApproved"] is True
            and review["rqApproved"] is True and review["deploymentAuthenticated"] is True,
            "exact independent approval or deployment missing")
    lease = observe_lease()
    require(lease["reservation"] == expected["reservation"] and lease["operation"] == OPERATION
            and lease["parentPid"] == expected["parentPid"]
            and lease["parentCreationFiletime"] == expected["parentCreationFiletime"]
            and lease["canonicalR4"] is True, "canonical R4 does not bind the original process")
    script = directory / SOURCE
    source = read_stable(script, limit=65536)
    require(digest(source[0]) == expected["sourceSha256"], "native source differs")
    require(verify_runtime() is True, "native runtime pin differs")
    temp = directory / "temp"
    require(temp.is_dir() and temp.resolve(strict=True) == temp and
            not temp.lstat().st_file_attributes & 0x400, "native temporary directory differs")
    argv = argv_for(PIX, script)
    raw = (json.dumps(dict(expected, command=argv, retryAllowed=False), sort_keys=True) + "\n").encode()
    with (directory / "launch-intent.json").open("xb") as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())
    with (directory / "native-stdout.log").open("xb") as stdout, (directory / "native-stderr.log").open("xb") as stderr:
        require(read_stable(script, limit=65536) == source and verify_runtime() is True, "native input changed")
        require(observe_review() == review and observe_lease() == lease, "native authority changed before create")
        require(observe_pixinsight() == [], "PixInsight inventory not empty or uncertain")
        memory = precreate()
        require(memory["availablePhysicalBytes"] >= 8 * 1024**3 and
                memory["availableCommitBytes"] >= 12 * 1024**3, "native memory reserve too low")
        create = subprocess.Popen if flight is None else flight
        return create(argv, cwd=directory, env={**os.environ, "TEMP": str(temp), "TMP": str(temp)},
                      stdin=subprocess.DEVNULL, stdout=stdout, stderr=stderr)
