"""Check two independent Android weather probe reports from the isolated debug app."""
from pathlib import Path
import argparse

EXPECTED = [
    "Android API 35",
    "PASS cold 33",
    "PASS brokenLegacy 33",
    "PASS legacy 282",
    "PASS refresh 282",
    "PASS offline 282",
    "PASS abortedWrite 282",
    "PASS removed 281",
    "PASS offlineRemoved 281",
    "PASS sentinel 281",
    "PASS badUtf8 281",
    "DONE",
]


def check(first, second):
    if first.samefile(second):
        raise ValueError("Provide two separate reports")
    for path in (first, second):
        if path.read_text(encoding="utf-8").splitlines() != EXPECTED:
            raise ValueError(f"Incomplete or unexpected Android replay: {path.name}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("first", type=Path)
    parser.add_argument("second", type=Path)
    args = parser.parse_args()
    check(args.first, args.second)
    print("PASS: both API 35 reports match the ten expected scenarios")
