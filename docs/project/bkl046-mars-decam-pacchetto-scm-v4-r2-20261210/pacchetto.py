"""Rebuild the frozen operator runtime with the close-evidence reader."""

import argparse
from hashlib import sha256
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
PREVIOUS = ROOT / "BKL046-MARS-DECam-Pacchetto-Operativo-V4-20261210/pacchetto.py"
PREVIOUS_SHA = "da19d989ca4cf4db3e3318e296c726d309031311fc83a31260c3cd3c5ecf2f9d"
REF = "6c041c97fa61cf47520e2b7e56223a2c102f0aa2"
ENTRY = "BKL046-MARS-DECam-Lettore-Chiusura-Operativo-V4-20261210/ingresso.py"


def build(gh):
    raw = PREVIOUS.read_bytes()
    if sha256(raw).hexdigest() != PREVIOUS_SHA:
        raise ValueError("Frozen runtime builder differs")
    engine = {"__name__": "pinned_decam_package_builder", "__file__": str(PREVIOUS)}
    exec(compile(raw, str(PREVIOUS), "exec"), engine)
    material = dict(engine["MATERIAL"])
    material["Canale-Osservatore-Operativo-V4"] = ("relay.py", "verifica-pacchetto.cjs")
    material["Lettura-Materiali-Operativa-V4"] = ("materiale-operativo.cjs",)
    material["Lettore-Chiusura-Operativo-V4"] = ("ingresso.py", "chiusura.py", "proposta.cjs", "worker-operativo.cjs")
    engine.update(REF=REF, INGRESS=ENTRY, MATERIAL=material, FROZEN=(*engine["FROZEN"],
                  "BKL046-MARS-DECam-Terminale-Differenziale-20261209/osserva.cjs"))
    return engine["build"](gh)


def main(args):
    manifest, archive, tools = build(args.gh)
    tools["keep"](args.output / "manifest-runtime.json", tools["encode"](manifest))
    tools["keep"](args.output / "runtime.zip", archive)
    print(json.dumps({"runtimeFilesVerified": len(manifest["files"]),
                      "externalFilesVerified": len(manifest["externalFiles"]),
                      "archiveSha256": sha256(archive).hexdigest()}, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--gh", required=True)
    parser.add_argument("--output", required=True, type=Path)
    main(parser.parse_args())
