"""Rebuild the receipt runtime with the shared, pinned public evidence."""
from hashlib import sha256
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parent
BASE = ROOT.parent
PREVIOUS = BASE / "BKL046-MARS-DECam-Distribuzione-Ricevute-R5-20261210/pacchetto.py"
PREVIOUS_PIN = "655b0ea8735d2bb229275123b7f9048c8d143192921535a974bdd441df2c46b2"
PROOFS = BASE / "BKL046-MARS-DECam-Prove-Pubbliche-R5-20261210"
ENTRY_PIN = "4ce3cf43fbcd4af8147989fef112a5876f668403df2e50f6ab05991902629b36"
MEMBERS = {
    "attestazione.py": "a33a32d0068185e126104df0b640ec7aec926281176f54588d12b39c4b7c72ec",
    "verifica.cjs": "989371f0cc285fd92449e87d1cab09f72308274eec055d0d7c679e775b8e1ea1",
    "prove-pubbliche.json": "a46564cb9dbd5747cf546b66841beaaf1bdc2e5fd588e231fe03a3aba57f9df7",
}


def runtime():
    raw = PREVIOUS.read_bytes()
    if sha256(raw).hexdigest() != PREVIOUS_PIN:
        raise ValueError("DECAM_SEALED_RUNTIME_BASE_PIN")
    api = {"__name__": "pinned_previous_receipt_runtime", "__file__": str(PREVIOUS)}
    exec(compile(raw, str(PREVIOUS), "exec"), api)
    original = api["material"]

    def material():
        files = original()
        if len(files) != 80 or api["ENTRY"] not in files:
            raise ValueError("DECAM_SEALED_RUNTIME_BASE_INVENTORY")
        for name, pin in MEMBERS.items():
            path = PROOFS / name
            member = path.relative_to(BASE).as_posix()
            if member in files or not api["MEMBER"].fullmatch(member):
                raise ValueError("DECAM_SEALED_RUNTIME_MEMBER")
            files[member] = api["checked"](path, pin)
        files[api["ENTRY"]] = api["checked"](ROOT / "servizio.py", ENTRY_PIN)
        return files

    # Keep the existing archive, NTFS and atomic staging rules for the successor.
    api["material"] = material
    return api


if __name__ == "__main__":
    api = runtime()
    manifest, archive = api["build"]()
    if api["build"]() != (manifest, archive) or len(api["inspect"](manifest, archive)) != 83:
        raise ValueError("DECAM_SEALED_RUNTIME_REBUILD")
    for leaf, content in (("manifest-runtime.json", manifest), ("receiver-runtime.zip", archive)):
        file = ROOT / leaf
        if file.exists():
            api["checked"](file, api["digest"](content))
        else:
            with file.open("xb") as writer:
                writer.write(content)
    print(json.dumps({"files": 83, "manifestSha256": api["digest"](manifest),
                      "archiveSha256": api["digest"](archive)}))
