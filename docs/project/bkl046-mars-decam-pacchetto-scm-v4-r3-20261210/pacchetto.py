"""Freeze the SCM runtime together with the reviewed scientific-parent candidate."""

import argparse
from hashlib import sha256
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
PREVIOUS = ROOT / "BKL046-MARS-DECam-Pacchetto-Operativo-V4-20261210/pacchetto.py"
PREVIOUS_SHA = "da19d989ca4cf4db3e3318e296c726d309031311fc83a31260c3cd3c5ecf2f9d"
REF = "3aeab2dc2615fe20495ff131b3bd304027b021d5"
ENTRY = "BKL046-MARS-DECam-Lettore-Chiusura-Operativo-V4-20261210/ingresso.py"
PARENT = "BKL046-MARS-DECam-Bootstrap-Padre-V4-R2-20261210"
PARENT_SHA = "3b84a09a9a67dff97636934824b3b867f30a547b6fdd03e02e6688b075c63d8e"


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
    material["Bootstrap-Padre-V4-R2"] = ("launcher-sorgenti.zip", "manifest-candidato.json")
    engine.update(REF=REF, INGRESS=ENTRY, MATERIAL=material, FROZEN=(*engine["FROZEN"],
                  "BKL046-MARS-DECam-Terminale-Differenziale-20261209/osserva.cjs"),
                  BOOT=PARENT, BOOT_MANIFEST_PIN=PARENT_SHA)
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
