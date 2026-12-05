"""Verify the archived Variable15 WinForms evidence and isolated R4 release."""
from datetime import datetime
from hashlib import sha256
import json
from pathlib import Path
import re
import struct
import sys

FILES = {
    "riscontro.json": 16384, "console.txt": 16384, "frame.bmp": 4194304,
    "custodia-replica/r4-released.json": 4096,
    "custodia-replica/uscite.bin": 262144,
    "custodia-replica/diagnostics.json": 2097152,
    "custodia-replica/numerical-seal.json": 4096,
}
PREFIX = "DSG_BKL046_VARIABLE15_TERMINAL_V1"
HEX = re.compile(r"[0-9a-f]{64}")
UUID = re.compile(r"[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}")


def require(ok, label):
    if not ok:
        raise ValueError(label)


def digest(raw):
    return sha256(raw).hexdigest()


def utc(value):
    dt = datetime.fromisoformat(value)
    require(dt.utcoffset() is not None and dt.utcoffset().total_seconds() == 0, "UTC")
    return dt


def verify(files):
    run, release, seal = (json.loads(files[name]) for name in (
        "riscontro.json", "custodia-replica/r4-released.json", "custodia-replica/numerical-seal.json"))
    require(run["witnessWasPowerShellWinForms"] is True and run["nativeExecutions"] == 0
            and run["canonicalRegistryAccessed"] is False, "FIXTURE_SCOPE")
    window, obs, exited, custody = (run[key] for key in ("window", "observation", "exit", "custody"))
    fields = ("pid", "creationFiletime", "sessionId", "windowId")
    require(all(window[k] == obs[k] == exited[k] for k in fields)
            and type(window["pid"]) is int and window["pid"] > 0
            and type(window["sessionId"]) is int and window["sessionId"] > 0
            and re.fullmatch(r"[1-9][0-9]+", window["creationFiletime"])
            and re.fullmatch(r"0x[1-9a-f][0-9a-f]*", window["windowId"]), "WINDOW_IDENTITY")
    scope = obs["requestId"], obs["reservation"]
    require(all(UUID.fullmatch(x) for x in scope)
            and scope == (exited["requestId"], exited["reservation"])
            and scope[1] == release["reservation"], "REQUEST_RESERVATION")
    require(exited["normalClose"] is True and exited["sameHandle"] is True
            and type(exited["code"]) is int and exited["code"] == 0, "ORIGINAL_EXIT")
    require(digest(files["custodia-replica/r4-released.json"]) == run["coordinatorReleaseSha256"]
            and release["protocol"] == "DSG_PI_SERIAL_V1" and release["milestone"] == "BKL-046"
            and release["operation"] == "BKL046_VARIABLE15_STORAGE_REPLICA_001"
            and type(release["coordinatorPid"]) is int and release["coordinatorPid"] > 0
            and type(release["parentExitCode"]) is int and release["parentExitCode"] == exited["code"], "R4_RELEASE")
    require(utc(release["startedUTC"]) <= utc(exited["closedUtc"]) <= utc(exited["exitedUtc"])
            <= utc(release["releasedUTC"]), "CLOSE_EXIT_RELEASE_ORDER")
    require(digest(files["custodia-replica/uscite.bin"]) == custody["packedSha256"]
            and digest(files["custodia-replica/diagnostics.json"]) == custody["diagnosticSha256"]
            and digest(files["custodia-replica/numerical-seal.json"]) == exited["sealSha256"]
            and seal["schema"] == "BKL046_VARIABLE15_NUMERICAL_SEAL_V1"
            and seal["manifestSha256"] == custody["packedSha256"]
            and HEX.fullmatch(seal["bindingSha256"]) and seal["cases"] == 72, "ARCHIVED_PAYLOAD")
    console = files["console.txt"]
    require(digest(console) == obs["consoleSha256"], "CONSOLE_PIN")
    markers = [line.split() for line in console.decode("utf-8").splitlines() if line.startswith(PREFIX)]
    require(len(markers) == 1 and len(markers[0]) == 6 and markers[0][0] == PREFIX
            and tuple(markers[0][1:3]) == scope and all(HEX.fullmatch(x) for x in markers[0][3:])
            and markers[0][-1] == custody["packedSha256"], "CONSOLE_SCOPE")
    bmp = files["frame.bmp"]
    require(digest(bmp) == obs["captureSha256"] == exited["captureSha256"], "FRAME_PIN")
    require(bmp[:2] == b"BM" and len(bmp) >= 54, "FRAME_HEADER")
    length, _, offset, dib, width, height, planes, depth, codec = struct.unpack_from("<IIIIiiHHI", bmp, 2)
    require(length == len(bmp) and dib >= 40 and width > 0 and height != 0 and planes == 1
            and depth in (24, 32) and codec == 0 and 14 + dib <= offset < length
            and offset + ((width * depth + 31) // 32) * 4 * abs(height) <= length, "FRAME_GEOMETRY")
    return [width, abs(height)]


def run(root, expected_report, report):
    files = {}
    for name, limit in FILES.items():
        with (root/name).open("rb") as stream:
            files[name] = stream.read(limit+1)
        require(0 < len(files[name]) <= limit, "ARCHIVE_MEMBER_SIZE")
    require(digest(files["riscontro.json"]) == expected_report, "PUBLISHED_REPORT_PIN")
    dimensions = verify(files)
    cases = {}

    def reject(label, expected, mutate):
        test = dict(files)
        mutate(test)
        try:
            verify(test)
        except ValueError as exc:
            require(str(exc) == expected, f"WRONG_REFUSAL:{label}:{exc}")
        else:
            raise RuntimeError(f"ACCEPTED:{label}")
        cases[label] = expected

    def change_report(test, section, key, value):
        data = json.loads(test["riscontro.json"])
        data[section][key] = value
        test["riscontro.json"] = json.dumps(data).encode()

    def alter_release(test, field, value):
        name = "custodia-replica/r4-released.json"
        value_set = json.loads(test[name])
        value_set[field] = value
        test[name] = json.dumps(value_set).encode()
        record = json.loads(test["riscontro.json"])
        record["coordinatorReleaseSha256"] = digest(test[name])
        test["riscontro.json"] = json.dumps(record).encode()

    reject("differentPid", "WINDOW_IDENTITY", lambda p: change_report(p,"exit","pid",1))
    reject("unretainedHandle", "ORIGINAL_EXIT", lambda p: change_report(p,"exit","sameHandle",False))
    reject("differentLeaseWithRecomputedHash", "REQUEST_RESERVATION",
           lambda p: alter_release(p,"reservation","11111111-1111-4111-8111-111111111111"))
    reject("releaseBeforeExitWithRecomputedHash", "CLOSE_EXIT_RELEASE_ORDER",
           lambda p: alter_release(p,"releasedUTC","2026-12-03T05:13:20.005075+00:00"))
    reject("foreignOperationWithRecomputedHash", "R4_RELEASE",
           lambda p: alter_release(p,"operation","BKL046_VARIABLE15_CFA_PROJECTIVE_DSG_SHARED_001"))
    for name, label in (("frame.bmp","FRAME_PIN"),("console.txt","CONSOLE_PIN"),
                        ("custodia-replica/diagnostics.json","ARCHIVED_PAYLOAD")):
        reject(name,label,lambda p,name=name:p.update({name:p[name]+b"\0"}))
    result = {"framePixels":dimensions,"verifiedSha256":{k:digest(v) for k,v in files.items()},
              "negativeControls":cases,"scope":"archived WinForms/R4 replica evidence",
              "nativeScientificExecutions":0,"canonicalAdmission":False}
    with report.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(result,out,sort_keys=True,indent=2)
        out.write("\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]),sys.argv[2],Path(sys.argv[3]))
