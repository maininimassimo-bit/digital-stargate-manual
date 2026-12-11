"""Use the fixed three-arm MGC measurement on pinned native-format inputs."""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys


ROOT = Path(__file__).resolve().parent
OLD = ROOT.parent / "BKL046-MARS-DECam-valutatore-differenziale-MGC-20261203/valuta.py"
READER = ROOT.parent / "BKL046-MARS-MGC-XISF-Zlib-20261209/leggi.py"
PINS = {
    OLD: "9e97d37e1bbe115d16cd13c2d88dab0cb1761689e07d6f2a087b405352405309",
    READER: "928de3a7dd689f6872c9a64da512befefdde05642c03e9d7d666712baa2742a7",
}
ARMS = ("original", "gradientOnly", "gradientAndSources")
MAX_MODEL_BYTES = 128*1024**2


def build(archive, decoder):
    for path, digest in PINS.items():
        if sha256(path.read_bytes()).hexdigest() != digest:
            raise ValueError(f"Fixed evaluator component differs: {path.name}")
    base = runpy.run_path(str(OLD))
    read = runpy.run_path(str(READER))["load_product"](decoder)
    dataset = archive / "BKL046-MARS-DECam-ingressi-differenziali-MGC-20261203"
    experiment = base["Differential"](dataset, archive, decoder)
    # Differential.evaluate verifies each raw digest before it calls this decoder.
    experiment.parse = lambda data: read(data, sha256(data).hexdigest())
    return experiment


def associated_models(manifest, directory):
    def unique(items):
        decoded = {}
        for key, value in items:
            if key in decoded:
                raise ValueError("MGC_MODEL_MANIFEST_DUPLICATE")
            decoded[key] = value
        return decoded

    with manifest.open("rb") as stream:
        raw = stream.read(65537)
    if len(raw) > 65536:
        raise ValueError("MGC_MODEL_MANIFEST_SIZE")
    rows = json.loads(raw, object_pairs_hook=unique)
    if not isinstance(rows, dict) or set(rows) != set(ARMS):
        raise ValueError("DIFFERENTIAL_ARM_SET")
    directory = directory.resolve(strict=True)
    models, pins = {}, {}
    seen = set()
    for arm in ARMS:
        row = rows[arm]
        if not isinstance(row, dict) or set(row) != {"file", "sha256"}:
            raise ValueError("MGC_MODEL_MANIFEST_ENTRY")
        filename, pin = row["file"], row["sha256"]
        if (not isinstance(filename, str) or Path(filename).name != filename
                or not filename.lower().endswith(".xisf") or not isinstance(pin, str)
                or len(pin) != 64 or any(c not in "0123456789abcdef" for c in pin)):
            raise ValueError("MGC_MODEL_MANIFEST_ENTRY")
        model = (directory / filename).resolve(strict=True)
        if model.parent != directory or model in seen:
            raise ValueError("MGC_MODEL_FILE_LOCATION")
        seen.add(model)
        with model.open("rb") as stream:
            data = stream.read(MAX_MODEL_BYTES+1)
        if len(data) > MAX_MODEL_BYTES:
            raise ValueError("MGC_MODEL_FILE_SIZE")
        models[arm], pins[arm] = data, pin
    return models, pins


def main(output, archive, decoder, manifest, directory):
    models, pins = associated_models(manifest, directory)
    measurements = build(archive, decoder).evaluate(models, pins)
    result = {"schema": "BKL046_MGC_DIFFERENTIAL_XISF_READBACK_V2",
              "measurements": measurements, "inputProvenanceAttested": False,
              "nativeUnitsAttested": False, "scientificClosure": False}
    with output.open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(json.dumps(result, indent=2, sort_keys=True, allow_nan=False) + "\n")


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
