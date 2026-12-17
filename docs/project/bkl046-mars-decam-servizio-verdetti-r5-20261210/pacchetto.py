"""Extend the pinned sealed-proof runtime with the independent review checks."""
from hashlib import sha256
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parent
BASE = ROOT.parent
PREVIOUS = BASE / "BKL046-MARS-DECam-Runtime-Prove-Sigillate-R5-20261210/pacchetto.py"
PREVIOUS_PIN = "b305779c40e79cce859126e71d114eaf6485bce5aa6360312c0b06e4313b6889"
WORKER = "BKL046-MARS-DECam-Dispatch-Ricevute-R5-20261210/emissione.cjs"
WORKER_PIN = "ded70454cc3337b661db5a2ac951ddf439e6f6baa709f79521a6ce9f9d97a5c8"
ENTRY_PIN = "27a3f2edb997e72f4ea42ab33edf0fec306e965ee7cbffbc4503faf740e29132"
EXTRA = {
    ROOT.name + "/osservazione.py": "eeaad1a0fec6eab7ff3a5ac2a8303ac348c68b2b207a83ba7aa88eb81632cd12",
    "BKL046-MARS-DECam-Guardia-Verdetti-R5-20261210/guardia.cjs":
        "db0eb195feb7e0f60cdabd566e21309710567feb543b3a1d57599c68f8a9e13d",
    "BKL046-MARS-DECam-Prova-Verdetti-R5-20261210/verdetto.cjs":
        "d9498649e883a8b0117d9a480712e8a057c37e42f2790f324c39a2de72e0b410",
}


def runtime():
    raw = PREVIOUS.read_bytes()
    if sha256(raw).hexdigest() != PREVIOUS_PIN:
        raise ValueError("DECAM_REVIEW_RUNTIME_BASE_PIN")
    scope = {"__name__": "pinned_sealed_receipt_runtime", "__file__": str(PREVIOUS)}
    exec(compile(raw, str(PREVIOUS), "exec"), scope)
    api = scope["runtime"]()
    original = api["material"]

    def material():
        files = original()
        if len(files) != 83 or api["ENTRY"] not in files or WORKER not in files:
            raise ValueError("DECAM_REVIEW_RUNTIME_BASE_INVENTORY")
        for member, pin in EXTRA.items():
            if member in files or not api["MEMBER"].fullmatch(member):
                raise ValueError("DECAM_REVIEW_RUNTIME_MEMBER")
            files[member] = api["checked"](BASE / member, pin)
        files[api["ENTRY"]] = api["checked"](ROOT / "servizio.py", ENTRY_PIN)
        files[WORKER] = api["checked"](ROOT / "emissione.cjs", WORKER_PIN)
        return files

    api["material"] = material
    return api


if __name__ == "__main__":
    api = runtime()
    manifest, archive = api["build"]()
    if api["build"]() != (manifest, archive) or len(api["inspect"](manifest, archive)) != 86:
        raise ValueError("DECAM_REVIEW_RUNTIME_REBUILD")
    for leaf, content in (("manifest-runtime.json", manifest), ("receiver-runtime.zip", archive)):
        file = ROOT / leaf
        if file.exists():
            api["checked"](file, api["digest"](content))
        else:
            with file.open("xb") as writer:
                writer.write(content)
    print(json.dumps({"files": 86, "manifestSha256": api["digest"](manifest),
                      "archiveSha256": api["digest"](archive)}))
