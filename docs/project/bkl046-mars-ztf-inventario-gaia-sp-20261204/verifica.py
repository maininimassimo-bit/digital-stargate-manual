import json
from hashlib import file_digest, sha256
from pathlib import Path
import re
import sys
import xml.etree.ElementTree as ET


CHECKSUM_PIN = "f1c0522805dfbb8c825fbe1af99091525b8e6ca132dab59f47e68a2f66dd8f2c"
NAMES_PIN = "d07afb84d027e004266f58235826b63cd69bf416f2cbe8bc14dd459418bf5109"
RECEIPT_PIN = "eaf92df0cfb717d5c4b1680ea79c284c9e5e56afceb01a443e74a6ba2f8755e3"
WRAPPER_PIN = "be6aef58f85ce86cd174bf6354529fc43a63acb598aae543f5cff7541284182a"


def read_exact(path, digest):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError(f"Pin differs: {path.name}")
    return raw


def identity(path):
    value = path.stat()
    return (value.st_dev, value.st_ino, value.st_size, value.st_mtime_ns)


def verify(catalog, profile, wrapper, out):
    names = json.loads(read_exact(catalog / "elenco-ufficiale-small-set.json", NAMES_PIN))
    checks = read_exact(catalog / "checksums-sha256", CHECKSUM_PIN)
    archived = json.loads(read_exact(catalog / "BKL046-Gaia-DR3-SP-frammento-verificato-v1.json", RECEIPT_PIN))
    rows = checks.decode("ascii").splitlines()
    pins = {}
    for row in rows:
        digest, leaf = row.split()
        if not re.fullmatch(r"[a-f0-9]{64}", digest) or leaf in pins or not re.fullmatch(
                r"gdr3sp-1[.]0[.]0-s-0[1-4][.]xpsd", leaf):
            raise ValueError("Unexpected checksum record")
        pins[leaf] = digest
    if len(names) != 4 or set(names) != set(pins) or archived["sourceChecksumSha256"] != CHECKSUM_PIN:
        raise ValueError("Gaia Small Set scope differs")
    receipts = {row["name"]: row for row in archived["gaiaDr3Sp"]}
    verified = []
    for leaf in sorted(pins):
        path = catalog / leaf
        first = identity(path)
        with path.open("rb") as f:
            actual = file_digest(f, "sha256").hexdigest()
        second = identity(path)
        if first != second or receipts[leaf]["byteLength"] != first[2] or actual != pins[leaf]:
            raise ValueError(f"Catalog file differs: {leaf}")
        verified.append(dict(name=leaf, byteLength=first[2], sha256=actual))
        print(f"Verified {leaf}", flush=True)

    program = read_exact(wrapper, WRAPPER_PIN)
    for required in (b'G.command = "get-info"', b'G.dataRelease = 4', b'G.executeGlobal()', b'!G.isValid'):
        if required not in program:
            raise ValueError("Installed availability check differs")
    raw = profile.read_bytes()
    config = ET.fromstring(raw)
    fragments = [str(x) for node in config.iter() for x in (node.text, *node.attrib.values()) if x]
    file_reference_count = sum(any(leaf.lower() in text.lower() for leaf in names) for text in fragments)
    if raw != profile.read_bytes():
        raise ValueError("Profile changed during readback")
    record = dict(schema="BKL046_MARS_GAIA_SMALL_SET_ARCHIVE_READBACK_V1", verifiedSmallSet=verified,
                  totalBytes=sum(row["byteLength"] for row in verified), checksumFileSha256=CHECKSUM_PIN,
                  installedAvailabilityWrapperSha256=WRAPPER_PIN,
                  inspectedCoreSettingsCatalogFileReferences=file_reference_count,
                  gaiaGetInfoExecuted=False, nativeCatalogConfigurationVerified=False,
                  admissionRequested=False, pixInsightStarted=False)
    with out.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(record, f, sort_keys=True, indent=2)
        f.write("\n")


if __name__ == "__main__":
    verify(*(Path(x) for x in sys.argv[1:]))
