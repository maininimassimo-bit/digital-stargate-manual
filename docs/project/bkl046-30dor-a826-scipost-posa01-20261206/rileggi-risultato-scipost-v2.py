"""Read back the archived result of one controlled A826 scipost trial."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
import tarfile
import tempfile

GIB = 1024**3
BUF = 4 * 1024**2
REQUIRED_FITS = {
    "DATACUBE_FINAL.fits", "IMAGE_FOV_0001.fits",
    "OBJECT_RESAMPLED.fits", "PIXTABLE_REDUCED_0001.fits",
}
METADATA = {
    "products.sha256", "ingressi.json", "execution.log", "packages.txt", "resource-samples.txt",
    "counters-before.txt", "counters-after.txt", "exit-code.txt",
}
PLUGIN = "a7ea7cbd63cb8e4b6c261f4ff870df7806f4eccc8696a1055844b8e021c7167a"


class BoundedReader:
    def __init__(self, stream, length):
        self.stream, self.remaining = stream, length
        self.digest = sha256()

    def read(self, length):
        data = self.stream.read(min(length, self.remaining))
        self.remaining -= len(data)
        self.digest.update(data)
        return data


def result_marker(path):
    lines = path.read_text(encoding="utf-8").splitlines()
    markers = ("DSG_SCIPOST_INPUT_VERIFIED", "DSG_SCIPOST_BEGIN", "DSG_SCIPOST_OK")
    if any(lines.count(marker) != 1 for marker in markers) or any(
        line.startswith("DSG_SCIPOST_ABORT") for line in lines
    ):
        raise ValueError("Guest did not confirm the entire result")
    records = [(i, m) for i, line in enumerate(lines)
               if (m := re.fullmatch(r"DSG_SCIPOST_RESULT (\d+) ([0-9a-f]{64})", line))]
    (index, record), = records
    if not lines.index(markers[0]) < lines.index(markers[1]) < index < lines.index(markers[2]):
        raise ValueError("Guest result markers are out of sequence")
    length = int(record[1])
    if not 0 < length <= 32*GIB or length % 512:
        raise ValueError("Result is outside its dedicated disk envelope")
    return length, record[2]


def extract(disk, length, checksum, directory):
    results = {}
    with disk.open("rb") as stream:
        readback = BoundedReader(stream, length)
        with tarfile.open(fileobj=readback, mode="r|", bufsize=BUF) as archive:
            for entry in archive:
                fits = re.fullmatch(r"(?:[A-Z0-9_]+|fov_clean)\.fits", entry.name) is not None
                if (not entry.isfile() or not (fits or entry.name in METADATA)
                    or entry.name in results or not 0 < entry.size <= length
                    or (not fits and entry.size > 32*1024**2)):
                    raise ValueError(f"Unexpected result file: {entry.name}")
                digest = sha256()
                count = 0
                with archive.extractfile(entry) as payload, (directory / entry.name).open("xb") as file:
                    for part in iter(lambda: payload.read(BUF), b""):
                        digest.update(part)
                        file.write(part)
                        count += len(part)
                if count != entry.size:
                    raise ValueError(f"Short result file: {entry.name}")
                results[entry.name] = {"sha256": digest.hexdigest(), "bytes": count}
        while readback.read(BUF):
            pass
        if readback.remaining or readback.digest.hexdigest() != checksum:
            raise ValueError("Output disk does not match the guest TAR SHA-256")
    if set(results) & METADATA != METADATA or not REQUIRED_FITS <= results.keys():
        raise ValueError("Incomplete result inventory")
    return results


def validate(directory, results, delivery_path):
    proof = json.loads((directory / "ingressi.json").read_bytes())
    raw = delivery_path.read_bytes()
    delivery = json.loads(raw)
    if (proof["stage"] != delivery["stage"] or proof["verifiedMembers"] != 32
        or proof["pluginSha256"] != PLUGIN or proof["seedReceiptSha256"] != sha256(raw).hexdigest()
        or proof["transferSha256"] != delivery["transfer"]["sha256"]):
        raise ValueError("Result and frozen input delivery differ")
    if (directory / "exit-code.txt").read_text().strip() != "0":
        raise ValueError("Recipe exit was nonzero")

    products = {name: details for name, details in results.items() if name.endswith(".fits")}
    lines = (directory / "products.sha256").read_text(encoding="ascii").splitlines()
    claims = [re.fullmatch(r"([0-9a-f]{64})  ((?:[A-Z0-9_]+|fov_clean)\.fits)", line) for line in lines]
    if any(row is None for row in claims) or len(claims) != len(products) or (
        {row[2]: row[1] for row in claims} != {name: row["sha256"] for name, row in products.items()}
    ):
        raise ValueError("Per-product checksums do not match")

    log = (directory / "execution.log").read_text(encoding="utf-8")
    inputs = re.findall(r'Loading pixel table "[^"\r\n]*/(PIXTABLE_OBJECT_0001-\d{2}\.fits)"', log)
    expected = {f"PIXTABLE_OBJECT_0001-{n:02}.fits" for n in range(1,25)}
    if len(inputs) != 24 or set(inputs) != expected:
        raise ValueError("Recipe log does not show all 24 IFUs")
    for name in products:
        with fits.open(directory / name, memmap=True) as hdus:
            hdus.verify("exception")
            products[name]["extensions"] = [h.name for h in hdus]
            if name == "DATACUBE_FINAL.fits":
                data, stat = hdus["DATA"], hdus["STAT"]
                if len(data.shape) != 3 or data.shape != stat.shape or not all(data.shape):
                    raise ValueError("DATACUBE DATA and STAT geometry differs")
                products[name]["shapeZYX"] = list(data.shape)
                products[name]["coordinateTypes"] = [data.header[f"CTYPE{i}"] for i in (1,2,3)]

    counters = {}
    for location in ("before", "after"):
        path = directory / f"counters-{location}.txt"
        values = {key: int(count) for key,count in (line.split() for line in path.read_text().splitlines())}
        if set(values) != {"pswpin", "pswpout", "oom_kill"}:
            raise ValueError("Guest resource counters are incomplete")
        counters[location] = values
    delta = {key: counters["after"][key] - count for key,count in counters["before"].items()}
    if min(delta.values()) < 0:
        raise ValueError("Guest resource counters regressed")
    return {
        "stage": proof["stage"], "inputTransferSha256": proof["transferSha256"],
        "products": products, "verifiedInputIfus": len(inputs), "counterDelta": delta,
        "skySubtractionStartTextObserved": "Starting sky subtraction" in log,
        "scientificEquivalenceVerified": False,
    }


parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("serial", type=Path)
parser.add_argument("disk", type=Path)
parser.add_argument("delivery", type=Path)
parser.add_argument("runtime", type=Path)
parser.add_argument("project", type=Path)
parser.add_argument("archive", type=Path)
args = parser.parse_args()
sys.path.insert(0,str(args.runtime))
from astropy.io import fits

root = args.project.resolve(strict=True)
dest = args.archive.resolve()
if not dest.is_relative_to(root) or dest == root or dest.exists():
    raise ValueError("Use a new archive directory inside project storage")
length, checksum = result_marker(args.serial)
staging = Path(tempfile.mkdtemp(prefix=dest.name + "-incomplete-", dir=dest.parent))
results = extract(args.disk, length, checksum, staging)
proof = validate(staging, results, args.delivery)
proof.update({"tarBytes":length,"tarSha256":checksum,"archiveContentVerified":True})
with (staging / "riscontro-scipost.json").open("x", encoding="utf-8", newline="\n") as out:
    json.dump(proof, out, sort_keys=True, indent=2)
    out.write("\n")
staging.rename(dest)
print(json.dumps(proof, sort_keys=True))