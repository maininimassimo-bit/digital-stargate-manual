"""Verify the frozen scipost seed and copy payload from the read-only transfer."""
import argparse
from collections import Counter
from hashlib import file_digest, sha256
import json
from pathlib import Path
import re
import tarfile

PLUGIN_SHA256 = "a7ea7cbd63cb8e4b6c261f4ff870df7806f4eccc8696a1055844b8e021c7167a"
ROLE_COUNTS = {
    "PIXTABLE_OBJECT": 24, "ASTROMETRY_WCS": 1, "EXTINCT_TABLE": 1, "FILTER_LIST": 1,
    "LSF_PROFILE": 1, "STD_RESPONSE": 1, "STD_TELLURIC": 1, "SKY_LINES": 1, "SKY_CONTINUUM": 1,
}
GUEST_INPUT = "/mnt/dsg-scipost/input/"
RECIPE_ARGUMENTS = ["--skymethod=subtract-model", "--save=individual,stacked,cube,skymodel", "--format=sdpCube"]
NAME = r"[A-Za-z0-9._-]+\.fits"


def sha(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def read_sidecars(seed):
    report = json.loads((seed / "consegna.json").read_bytes())
    if report["recipeArguments"] != RECIPE_ARGUMENTS:
        raise ValueError("Recipe arguments differ from the frozen historical invocation")
    if set(report["sidecarDigests"]) != {"stage.sof", "SHA256SUMS"}:
        raise ValueError("Unexpected seed sidecars")
    for name in report["sidecarDigests"]:
        if sha(seed / name) != report["sidecarDigests"][name]:
            raise ValueError(f"{name}: seed sidecar differs")
    rows = (seed / "stage.sof").read_text(encoding="ascii").splitlines()
    sof = [re.fullmatch(re.escape(GUEST_INPUT) + f"({NAME}) ([A-Z_]+)", row) for row in rows]
    if any(row is None for row in sof) or Counter(row[2] for row in sof) != ROLE_COUNTS:
        raise ValueError("Unexpected SOF paths or role counts")
    names = [row[1] for row in sof]
    if names != report["inputOrder"] or len(set(names)) != 32:
        raise ValueError("Seed member names are not unique and ordered")
    objects = [row[1] for row in sof if row[2] == "PIXTABLE_OBJECT"]
    if objects != [f"PIXTABLE_OBJECT_0001-{n:02}.fits" for n in range(1, 25)]:
        raise ValueError("The SOF does not bind exactly one table per IFU in order")
    manifest = (seed / "SHA256SUMS").read_text(encoding="ascii").splitlines()
    sums = [re.fullmatch(f"([0-9a-f]{{64}})  ({NAME})", row) for row in manifest]
    if any(row is None for row in sums) or [row[2] for row in sums] != names:
        raise ValueError("SHA256SUMS does not match the ordered SOF members")
    return report, {row[2]: row[1] for row in sums}


class ArchiveReader:
    def __init__(self, stream, limit):
        self.stream = stream
        self.limit = limit
        self.bytes_read = 0
        self.sha = sha256()

    def read(self, length):
        data = self.stream.read(min(length, self.limit - self.bytes_read))
        self.bytes_read += len(data)
        self.sha.update(data)
        return data


def receive(source, target, info, expected):
    size = info["bytes"]
    if not isinstance(size, int) or size <= 0 or size % 512 or size > 16 * 1024**3:
        raise ValueError("Transfer size is outside the expected 16 GiB envelope")
    target.mkdir()
    with source.open("rb") as stream:
        reader = ArchiveReader(stream, size)
        received = []
        with tarfile.open(fileobj=reader, mode="r|", bufsize=1024**2) as archive:
            for index, entry in enumerate(archive):
                if index >= len(expected) or entry.name != list(expected)[index] or not entry.isfile():
                    raise ValueError(f"Unexpected transfer member: {entry.name}")
                if not 0 < entry.size <= size:
                    raise ValueError(f"{entry.name}: invalid member size")
                digest = sha256()
                with archive.extractfile(entry) as payload, (target / entry.name).open("xb") as out:
                    for part in iter(lambda: payload.read(1024**2), b""):
                        digest.update(part)
                        out.write(part)
                if digest.hexdigest() != expected[entry.name]:
                    raise ValueError(f"{entry.name}: guest input differs from host SHA-256")
                received.append(entry.name)
        while reader.read(1024**2):
            pass
        if reader.bytes_read != size or stream.read(1) or reader.sha.hexdigest() != info["sha256"]:
            raise ValueError("Transfer stream length or SHA-256 differs")
    if received != list(expected):
        raise ValueError("Incomplete transfer")
    return received


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("seed", type=Path)
    parser.add_argument("source", type=Path)
    parser.add_argument("plugin", type=Path)
    parser.add_argument("target", type=Path)
    parser.add_argument("receipt", type=Path)
    args = parser.parse_args()
    plugin_digest = sha(args.plugin)
    if plugin_digest != PLUGIN_SHA256:
        raise ValueError("scipost plugin differs before execution")
    report, expected = read_sidecars(args.seed)
    received = receive(args.source, args.target, report["transfer"], expected)
    result = {
        "stage": report["stage"], "verifiedMembers": len(received),
        "transferSha256": report["transfer"]["sha256"], "pluginSha256": plugin_digest,
        "seedReceiptSha256": sha(args.seed / "consegna.json"),
        "recipeExecuted": False,
    }
    with args.receipt.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(result, out, sort_keys=True, indent=2)
        out.write("\n")


if __name__ == "__main__":
    main()