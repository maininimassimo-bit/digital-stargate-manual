"""Verify recovered XISF revision 1 against the immutable BLU06 dependency manifest."""
from hashlib import sha256
import json
from pathlib import Path
import sys

PIN_MAP = "9ae9b59941944373d58398e8c38be366b44e2575439653fd228230282cf59252"
BASELINE = "42405b30499871ae16be018d532cc348d0209a638a76cd4e1248a39849995f0b"
SPEC = "e16ef59fb50f52c160175bdf280a1a4e4f1b82b348229c143d5509ce25df7075"


def checked(path, digest):
    data = path.read_bytes()
    if sha256(data).hexdigest() != digest:
        raise ValueError(f"{path.name}: incorrect SHA-256")
    return data


def main(pinmap, baseline, source, output):
    pins = json.loads(checked(pinmap, PIN_MAP))
    prior = json.loads(checked(baseline, BASELINE))
    entry, = [pin for pin in pins if pin["sha256"] == SPEC and pin["gitBlob"] is None]
    specifica = checked(source, SPEC)
    if len(specifica) != entry["length"] or b"This is Revision 1 of the XISF 1.0 specification" not in specifica:
        raise ValueError("Unexpected XISF original")
    aliases = len(entry["historicPaths"])
    result = {
        "schema": "BKL051_BLU06_RECOVERED_XISF_SPECIFICATION_V1",
        "priorPinMapSha256": PIN_MAP,
        "priorReconstructionSha256": BASELINE,
        "foundOnShare": "H",
        "originalSha256": SPEC,
        "originalBytes": len(specifica),
        "originalRevision": 1,
        "newVerifiedObjects": 1,
        "newMappedHistoricAliases": aliases,
        "verifiedObjectsAtLeast": prior["verifiedObjects"] + 1,
        "expectedObjects": prior["expectedObjects"],
        "mappedHistoricAliasesAtLeast": prior["mappedHistoricAliases"] + aliases,
        "expectedHistoricAliases": prior["expectedHistoricAliases"],
        "nativeReplay": False,
    }
    with output.open("x", encoding="utf-8", newline="\n") as file:
        json.dump(result, file, indent=2)
        file.write("\n")


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
