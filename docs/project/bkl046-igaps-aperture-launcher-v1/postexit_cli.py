"""Replay bound ZIP bytes supplied by the signature-verifying supervisor."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from types import ModuleType

PINS = {
    "terminal_contract": "80f892b2f1cd8291dfd74d6a78e6a247d249117b73c50a8fc599f625b74852da",
    "oracle_compare": "5e29703ea2d11f290e0c556b2191c404ca6984c735d62df5fb47242cbd811a0e",
    "aperture_postexit": "bab7ced8b39a5fba23869385657352da5717fc8596e1ddc90fa95324000d9450",
}


def main():
    mode, root_arg, *paths = sys.argv[1:]
    root = Path(root_arg)
    for name, pin in PINS.items():
        path = root / (name + ".py")
        with path.open("rb") as stream:
            raw = stream.read(131073)
        if not 0 < len(raw) <= 131072 or sha256(raw).hexdigest() != pin:
            raise ValueError("IGAPS_APPOST_VERIFIER_PIN")
        module = ModuleType(name)
        sys.modules[name] = module
        exec(compile(raw, str(path), "exec"), module.__dict__)
    verifier = sys.modules["aperture_postexit"]
    raw = sys.stdin.buffer.read(16385)
    if not 0 < len(raw) <= 16384:
        raise ValueError("IGAPS_APPOST_PACKET_SIZE")
    packet = json.loads(raw)
    if mode == "snapshot":
        source,target = map(Path,paths)
        pin = verifier.snapshot(source,target,packet["context"])
        print(json.dumps(dict(archiveSha256=pin)))
        return
    if mode != "replay":
        raise ValueError("IGAPS_APPOST_CLI_MODE")
    oracle,manifest,archive = map(Path,paths)
    content = verifier.read(archive, verifier.ARCHIVE_LIMIT)
    if len(content) != packet["archiveBytes"]:
        raise ValueError("IGAPS_APPOST_ARCHIVE_BYTES")
    print(json.dumps(verifier.replay(content, packet["archiveSha256"], packet["context"], oracle, manifest)))


if __name__ == "__main__":
    main()
