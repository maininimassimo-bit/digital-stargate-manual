"""Stage one verified A826 pose and bind its guest transfer to the input manifest."""
import argparse
from hashlib import file_digest, sha256
import json
from pathlib import Path
import re
import tarfile
import tempfile


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


class HashIO:
    def __init__(self, stream):
        self.stream = stream
        self.checksum = sha256()

    def read(self, size):
        data = self.stream.read(size)
        self.checksum.update(data)
        return data

    def write(self, data):
        written = self.stream.write(data)
        if written != len(data):
            raise OSError("Short transfer archive write")
        self.checksum.update(data)
        return written


def archive_payload(root, records, output):
    names = set()
    for entry in records:
        name = entry["name"]
        if not re.fullmatch(r"[A-Za-z0-9._-]+\.fits", name) or name in names:
            raise ValueError(f"Unexpected or repeated transfer member: {name}")
        names.add(name)
        if not re.fullmatch(r"[A-Z_]+", entry["role"]):
            raise ValueError("Unexpected SOF role")
    with output.open("xb") as stream:
        writer = HashIO(stream)
        with tarfile.open(fileobj=writer, mode="w|", format=tarfile.USTAR_FORMAT,
                          bufsize=4*1024**2, copybufsize=4*1024**2) as tar:
            for entry in records:
                source = (root / entry["path"]).resolve(strict=True)
                if not source.is_relative_to(root) or not source.is_file():
                    raise ValueError(f"Transfer source outside project storage: {entry['name']}")
                item = tarfile.TarInfo(entry["name"])
                item.size = entry["bytes"]
                with source.open("rb") as readback:
                    reader = HashIO(readback)
                    tar.addfile(item, reader)
                    if readback.read(1) or reader.checksum.hexdigest() != entry["sha256"]:
                        raise ValueError(f"Transfer source differs from verification: {entry['name']}")
        return {"bytes": stream.tell(), "sha256": writer.checksum.hexdigest()}


def build_records(root, inventory, bound, pose, science, sky):
    stage = inventory["stages"][pose-1]
    result = bound["stages"][pose-1]
    if stage["id"] != result["stage"] or not result["readyForControlledScipost"] or result["missingIfus"]:
        raise ValueError(f"Pose {pose} has not passed input verification")
    entries = []
    for edge in stage["inputs"]:
        role = edge["role"]
        if "asset" in edge:
            name = edge["asset"]
            record = inventory["staticAssets"][name]
            relative = record["path"]
        elif role == "PIXTABLE_OBJECT":
            name = edge["product"]
            match = re.fullmatch(r"PIXTABLE_OBJECT_0001-(0[1-9]|1[0-9]|2[0-4])\.fits", name)
            if match is None:
                raise ValueError(f"Unexpected IFU filename: {name}")
            record = result["products"][name]
            relative = (science / f"posa-{pose:02}" / f"IFU-{match[1]}" / name).relative_to(root).as_posix()
        elif role in {"SKY_LINES", "SKY_CONTINUUM"}:
            name = edge["product"]
            record = bound["sky"][name]
            relative = (sky / name).relative_to(root).as_posix()
        else:
            raise ValueError(f"Unknown SOF role: {role}")
        entries.append({"role": role, "name": name, "path": relative,
                        "bytes": record["bytes"], "sha256": record["sha256"]})
    if len(entries) != 32:
        raise ValueError("Expected 32 ordered inputs")
    return stage, entries


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("inventory", type=Path)
    parser.add_argument("verified", type=Path)
    parser.add_argument("science", type=Path)
    parser.add_argument("sky", type=Path)
    parser.add_argument("pose", type=int, choices=range(1, 5))
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    root = args.root.resolve(strict=True)
    target = args.destination.resolve()
    if target==root or not target.is_relative_to(root) or target.exists():
        raise ValueError("Use a new package destination inside project storage")
    inventory = json.loads(args.inventory.read_bytes())
    proof_bytes = args.verified.read_bytes()
    bound = json.loads(proof_bytes)
    if bound["inventorySha256"] != digest(args.inventory):
        raise ValueError("Input inventory differs from the verified artifact")
    stage, entries = build_records(root, inventory, bound, args.pose,
                                   args.science.resolve(strict=True), args.sky.resolve(strict=True))
    with tempfile.TemporaryDirectory(prefix=target.name+"-staging-", dir=target.parent) as temp:
        pending = Path(temp)/"delivery"
        pending.mkdir()
        transfer = archive_payload(root, entries, pending / "ingressi.tar")
        files = {
            "stage.sof": "".join(f"/mnt/dsg-scipost/input/{r['name']} {r['role']}\n" for r in entries),
            "SHA256SUMS": "".join(f"{r['sha256']}  {r['name']}\n" for r in entries),
        }
        for name, data in files.items():
            with (pending / name).open("xb") as stream:
                stream.write(data.encode())
        report = {
            "stage": stage["id"], "recipeArguments": stage["arguments"],
            "transfer": transfer, "inputOrder": [r["name"] for r in entries],
            "authoritySha256": sha256(proof_bytes).hexdigest(),
            "sidecarDigests": {name: sha256(value.encode()).hexdigest() for name, value in files.items()},
            "guestReadbackVerified": False, "recipeExecuted": False,
        }
        with (pending / "consegna.json").open("x", encoding="utf-8", newline="\n") as out:
            json.dump(report, out, sort_keys=True, indent=2)
            out.write("\n")
        pending.rename(target)


if __name__ == "__main__":
    main()