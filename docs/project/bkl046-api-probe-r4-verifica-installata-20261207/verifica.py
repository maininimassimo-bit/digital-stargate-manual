"""Read-only validation of the installed API-probe descriptors and their Python pin."""

from hashlib import sha256
import json
import os
from pathlib import Path
import sys


RUNTIME = Path("O:/dsg-shared-runtime-v3")
COORDINATOR = Path("K:/DigitalStarGate/pixinsight-coordination-20261114-r1")
DESCRIPTORS = {
    "a70f42a6b3039e1912efc59646b9dc41": "d9e1ebaf520a473a0e1773aac63609f09746857ac33072a2f43e50f1bc91345a",
    "70b7974e4a8f06ae1b82ed004e7db25c": "048c2a30302b31c8dfa4688e1a771fb0ad0be9b0511f873d664b247bbe316e27",
}


def digest(raw):
    return sha256(raw).hexdigest()


def require(condition, label):
    if not condition:
        raise ValueError(label)


def validate(raw, expected, length=None):
    require(digest(raw) == expected and (length is None or len(raw) == length), "Pinned bytes differ")
    return raw


def installed(path, expected):
    try:
        actual = digest(path.read_bytes())
    except FileNotFoundError as error:
        return dict(state="MISSING", winError=getattr(error, "winerror", None))
    except OSError as error:
        return dict(state="UNREADABLE", winError=getattr(error, "winerror", None))
    return dict(state="MATCH" if actual == expected else "DIFFERENT", sha256=actual)


def normalized(path):
    return os.path.normcase(os.path.normpath(path))


def audit():
    require(os.environ.get("COMPUTERNAME", "").upper() == "DSG-SHARED", "Wrong machine")
    current = COORDINATOR / "CURRENT.json"
    selector_bytes = current.read_bytes()
    selector = json.loads(selector_bytes)
    require(normalized(selector["root"]) == normalized(str(COORDINATOR))
            and normalized(selector["manifest"]) == normalized(str(COORDINATOR / "MANIFEST-R4.json"))
            and selector["protocol"] == "DSG_PI_COMMON_COORDINATION_R4", "Different R4 selector")
    manifest = json.loads(validate(Path(selector["manifest"]).read_bytes(), selector["manifestSha256"]))
    for row in manifest:
        validate(Path(row["Path"]).read_bytes(), row["Hash"].lower())
    require(set(selector["reviews"]) == {"ARB-R4.md", "RQ-R4.md"}, "Missing common policy reviews")
    for name, row in selector["reviews"].items():
        require(normalized(row["path"]) == normalized(str(COORDINATOR / name))
                and row["result"] == "APPROVED", "Different review reference")
        validate(Path(row["path"]).read_bytes(), row["sha256"])

    results = []
    distinct_rows = set()
    for operation, pin in DESCRIPTORS.items():
        descriptor = RUNTIME / f"BKL051-scientific-descriptor-{operation}.json"
        data = json.loads(validate(descriptor.read_bytes(), pin))
        require(data["protocol"] == "DSG_CAL_API_ROOT_PACKAGE_V1"
                and data["scope"]["operationRef"] == operation, "Wrong descriptor")
        rows = {normalized(row["path"]): row for row in data["rows"]}
        require(len(rows) == len(data["rows"]) == 69, "Expected 69 unique rows")
        for key, row in rows.items():
            validate(Path(row["path"]).read_bytes(), row["sha256"], row["byteLength"])
            distinct_rows.add((key, row["sha256"]))

        def pinned(path, expected=None):
            row = rows[normalized(path)]
            if expected is not None:
                require(row["sha256"] == expected, "Binding hash differs")
            return validate(Path(path).read_bytes(), row["sha256"], row["byteLength"])

        require(pinned(str(current)) == selector_bytes, "Different canonical selector")
        for path in data["modules"].values():
            pinned(path)
        for key in ("plan", "storageCode", "storageContract"):
            row = data[key]
            require(rows[normalized(row["path"])] == row, "Detached descriptor operand")
        require(data["plan"]["sha256"] == data["scope"]["planSha256"], "Plan hash differs")
        invocation = data["invocation"]
        args = invocation["argv"]
        require(args[:4] == ["-I", "-S", "-B", "-c"] and len(args) == 9, "Different invocation shape")
        pinned(args[-4], args[-3])
        bootstrap = json.loads(pinned(args[-2], args[-1]))
        require(bootstrap["bootstrapSha256"] == args[-3]
                and bootstrap["pythonExecutable"] == invocation["executable"], "Detached bootstrap binding")
        pinned(bootstrap["loaderPath"], bootstrap["loaderSha256"])
        sources = json.loads(pinned(bootstrap["sourcesManifestPath"], bootstrap["sourcesManifestSha256"]))
        require(bootstrap["sourcesManifestSha256"] == data["implementationSha256"]
                == data["scope"]["implementationSha256"], "Implementation fingerprint differs")
        for module in sources["modules"]:
            row = rows[normalized(str(Path(sources["root"]) / module["path"]))]
            require((module["sha256"], module["byteLength"]) == (row["sha256"], row["byteLength"]),
                    "Detached source module")
        expected = bootstrap["pythonExecutableSha256"]
        result = installed(Path(invocation["executable"]), expected)
        results.append(dict(descriptorSha256=pin, rows=len(rows), sourceModules=len(sources["modules"]),
            canonicalSelectorMatches=True, pythonExpectedSha256=expected, python=result,
            currentCodexPython=installed(Path(sys.argv[1]), expected),
            installedSignerPython=installed(Path(sys.executable), expected)))

    return dict(schema="BKL046_API_PROBE_R4_INSTALLED_AUDIT_V1", descriptions=results,
                distinctPinnedFiles=len(distinct_rows), commonPolicyManifestRows=len(manifest),
                commonPolicyReviewsVerified=len(selector["reviews"]), canonicalSelectorSha256=digest(selector_bytes),
                authoritativeRegistryAccessed=False, launchRequested=False, pixInsightStarted=False)


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, sort_keys=True))