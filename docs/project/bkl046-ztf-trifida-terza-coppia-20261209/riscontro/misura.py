"""Read back the candidate from the two recorded attempts, then use the pinned evaluator."""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys
import warnings

from astropy.wcs import FITSFixedWarning


HERE = Path(__file__).resolve().parent
ORIGINAL = HERE.parent / "BKL046-ZTF-Trifida-Ritagli-Estesi-20261209/misura.py"
PIN = "eee2cf34e6b7e4125386ef8e2bb69056ebe87cfb26135dc90e06c01096e3c332"


def main(root):
    warnings.filterwarnings("ignore", category=FITSFixedWarning)
    frozen = runpy.run_path(str(HERE / "acquisisci.py"))
    kit = frozen["KIT"]
    if sha256(kit.read_bytes()).hexdigest() != frozen["PIN"]:
        raise ValueError("Frozen FITS validator differs")
    api = runpy.run_path(str(kit))
    pairs = api["pin"](api["PREVIOUS"] / "piano.json", api["PLAN_PIN"])["nominatedPairs"]
    diagnostic = json.loads((HERE / "diagnosi.json").read_bytes())
    archived = {(row["stamp"], row["role"]): row for row in diagnostic["products"] if "sha256" in row}
    eligible = []
    objects = {}
    for pair in pairs:
        products = []
        for stamp in pair:
            stem = f"ztf_{stamp}_000282_zr_c11_o"
            for role in ("sciimg", "mskimg"):
                leaf = f"{stem}_q2_{role}.fits"
                stored = [folder / leaf for folder in (HERE / "fits-diagnosi", HERE / "fits")
                          if (folder / leaf).is_file()]
                if not stored:
                    continue
                chosen = stored[0]
                raw = chosen.read_bytes()
                geometry = api["check"](raw, stamp, stem, role)
                digest = sha256(raw).hexdigest()
                row = archived.get((stamp, role))
                if (row is not None and row["sha256"] != digest or geometry["minBorderPixels"] < 14
                        or len(raw) % 2880):
                    raise ValueError("FITS custody differs")
                if row is None and chosen.parent.name != "fits":
                    raise ValueError("Unexpected second-attempt product")
                products.append({"stamp": stamp, "role": role, "file": leaf, "sha256": digest,
                                 "bytes": len(raw), "geometry": geometry,
                                 "directory": chosen.parent.name, "url": row["url"] if row else None})
                objects[leaf] = chosen
        if len(products) == 4:
            if any(len({row["geometry"]["observation"] for row in products if row["stamp"] == stamp}) != 1
                   for stamp in pair):
                raise ValueError("Science image and mask observation differs")
            eligible.append((pair, products))
    if not eligible:
        raise ValueError("No complete nominated pair")
    pair, accepted = eligible[0]
    receipt = {"pair": pair, "accepted": accepted, "complete": True}
    receipt_bytes = (json.dumps(receipt, sort_keys=True, allow_nan=False) + "\n").encode()
    source = ORIGINAL.read_bytes()
    if sha256(source).hexdigest() != PIN:
        raise ValueError("Pinned photometry differs")
    code = source.decode()
    patches = {
        'receipt=json.loads(pinned(HERE/"recupero-singolo.json",RECEIPT_PIN))': 'receipt=RECEIPT',
        'found=[p/product["file"] for p in (HERE/"fits-verificati",HERE/"fits-recupero-mirato",HERE/"fits-recupero-singolo")\n                   if (p/product["file"]).is_file()]': 'found=[PRODUCT_PATHS[product["file"]]]',
    }
    for old, new in patches.items():
        if code.count(old) != 1:
            raise ValueError("Photometry input binding differs")
        code = code.replace(old, new)
    namespace = {"__file__": str(ORIGINAL), "__name__": "third_pair"}
    exec(compile(code, str(ORIGINAL), "exec"), namespace)
    namespace.update(RECEIPT=receipt, RECEIPT_PIN=sha256(receipt_bytes).hexdigest(), PRODUCT_PATHS=objects)
    result = namespace["main"](root)
    return {"schema": "BKL046_ZTF_TRIFID_THIRD_PAIR_READBACK_V1", "receipt": receipt,
            "receiptSha256": namespace["RECEIPT_PIN"], "priorEvaluatorSha256": PIN,
            "result": result, "independentNewExposures": 2, "nativeExecutions": 0, "scientificClosure": False}


if __name__ == "__main__":
    print(json.dumps(main(Path(sys.argv[1])), sort_keys=True, allow_nan=False))