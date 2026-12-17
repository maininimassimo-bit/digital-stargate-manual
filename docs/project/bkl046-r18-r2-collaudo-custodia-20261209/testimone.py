"""Deliberately synthetic process fixture for the local R18 observer."""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys


def main(output):
    root = Path(__file__).parent
    prior = root / "precedente"
    pins = {
        "verifica.py": "b5f86265a7d5cb7bb3da7b0223fdc8facc53a5ab89a563989873c59c1d15b089",
        "collauda.py": "c8b04483da59bb5ca52dcb2d1ee6e47e6a5d69a58ea114203b0a693f5fc1ca92",
    }
    for name, digest in pins.items():
        if sha256((prior / name).read_bytes()).hexdigest() != digest:
            raise ValueError(f"Synthetic fixture pin differs: {name}")
    sys.path.insert(0, str(prior))
    name = Path(__file__).stem
    if name not in ("valid", "nonzero", "absent", "altered"):
        raise ValueError("Unknown synthetic fixture")
    if name == "absent":
        return 0
    report = runpy.run_path(str(prior / "collauda.py"))["fixture"]()
    report["brokerTerminal"].update(timeouts=0, waitErrors={}, statusErrors={}, inconsistentSignaled=0,
                                    noticeError=None)
    if name == "altered":
        report["childAttestation"][-1]["proof"]["exitCode"] = 5
    with output.open("x", encoding="utf-8") as stream:
        json.dump(report, stream)
    return 32 if name == "nonzero" else 0


if __name__ == "__main__":
    raise SystemExit(main(Path(sys.argv[1])))
