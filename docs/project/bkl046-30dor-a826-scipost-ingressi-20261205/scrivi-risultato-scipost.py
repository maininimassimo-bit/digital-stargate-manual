"""Stream the guest result TAR to a dedicated block device and fsync it."""
import argparse
from hashlib import sha256
import os
from pathlib import Path
import sys


def transfer(source, output, capacity):
    digest = sha256()
    total = 0
    for part in iter(lambda: source.read(4 * 1024**2), b""):
        if total + len(part) > capacity:
            raise OSError("Result archive would exceed its dedicated disk")
        if output.write(part) != len(part):
            raise OSError("Short write to the dedicated result disk")
        digest.update(part)
        total += len(part)
    if not total or total % 512:
        raise ValueError("Empty or misaligned result TAR")
    output.flush()
    os.fsync(output.fileno())
    return total, digest.hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("device", type=Path)
    parser.add_argument("capacity", type=int)
    args = parser.parse_args()
    with args.device.open("r+b", buffering=0) as disk:
        size, checksum = transfer(sys.stdin.buffer, disk, args.capacity)
    print(f"{size} {checksum}")


if __name__ == "__main__":
    main()