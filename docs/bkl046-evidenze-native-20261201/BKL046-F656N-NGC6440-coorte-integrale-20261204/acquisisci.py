from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path
import runpy

HERE = Path(__file__).parent
ROOT = HERE.parent
GEOMETRY = "371666412ad945ec85f655e895d934f425932e7082523410a608447bc97d17b2"
GAIA = "67a730380310ec8d789cea1548e79a796e31c6061f17fe2502f8dbe89823c509"
ARCHIVES = {
    "BKL046-F656N-NGC6440-intervalli-profilo-v710": "555e18a0a551a5caa82ed1c3e383f0630df6e10e9b42c5df2ff1040384c26d30",
    "BKL046-F656N-NGC6440-visite-estese-20261204": "1a80319e30ef9a35ea74bcd181770b2cf5b067902324d96890601864c95a0d42",
    "BKL046-F656N-NGC6440-DQ-prova-riservata-20261204": "a246f6f19ae5b17c12a46d14ded09996b09267f7805cb85684b6129ccc0fa685",
}
FETCH_SHA = "7e6c97520772ad14b5fc9b16f93b1fd73b68edaa4cd08aa641edc080408cd060"
BASELINE = ROOT / "BKL046-F656N-NGC6440-supporto-gaia-coppie-20261204"


def checked(path, expected):
    data = path.read_bytes()
    if sha256(data).hexdigest() != expected:
        raise ValueError(f"Pin differs for {path.name}")
    return data


def write(path, obj):
    data = (json.dumps(obj, indent=2, sort_keys=True) + "\n").encode()
    if path.exists():
        if path.read_bytes() != data:
            raise ValueError(f"Frozen file differs: {path.name}")
    else:
        with path.open("xb") as file:
            file.write(data)
    return sha256(data).hexdigest()


def main():
    source = ROOT / "BKL046-F656N-NGC6440-visite-estese-20261204/geometria.json"
    data = json.loads(checked(source, GEOMETRY))
    rows = data["exposures"]
    helper = ROOT / "BKL046-F656N-HH399-due-chip-20261204/acquisisci-DQ.py"
    checked(helper, FETCH_SHA)
    tools = runpy.run_path(str(helper))
    fetch = tools["fetch"]
    fetch.__globals__["HERE"] = HERE
    previous = {}
    for folder, pin in ARCHIVES.items():
        doc = json.loads(checked(ROOT / folder / "ingressi.json", pin))
        if doc["gaiaSha256"] != GAIA:
            raise ValueError("GAIA cohort differs")
        for item in doc["files"]:
            key = item["root"]
            if key in previous or key not in rows:
                raise ValueError("Input appears twice or is outside program")
            path = ROOT / folder / item["file"]
            if path.stat().st_size != item["bytes"] or tools["digest"](path) != item["sha256"]:
                raise ValueError(f"Archived input changed: {key}")
            previous[key] = {"directory": folder, **item}
    new = sorted(rows.keys() - previous.keys())
    ordered = sorted(rows, key=lambda x: (rows[x]["date"], x))
    pairs = [(a, b) for a, b in combinations(ordered, 2) if rows[a]["date"] != rows[b]["date"]]
    if (len(rows), len(new), len(pairs)) != (30, 18, 420):
        raise ValueError(f"Unexpected cohort size: {len(rows)}, {len(new)}, {len(pairs)}")
    protocol = {"geometrySha256": GEOMETRY, "gaiaSha256": GAIA, "existingInputPins": ARCHIVES,
                "previous": sorted(previous), "new": new, "differentDatePairs": pairs,
                "minimum": 20, "declaredCriterion": "frozen Gaia crop and DQ support before numerical profile cuts"}
    plan = write(HERE / "protocollo.json", protocol)
    print(f"Protocollo congelato {plan}", flush=True)
    with ThreadPoolExecutor(max_workers=5) as pool:
        downloaded = list(pool.map(fetch, [(key, rows[key]) for key in new]))
    publication = {"gaiaSha256": GAIA, "protocolSha256": plan, "files": downloaded}
    print(write(HERE / "ingressi.json", publication), flush=True)


if __name__ == "__main__":
    main()