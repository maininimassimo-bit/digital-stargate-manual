"""Freeze the reviewed input bridge and the proposed SCM changes into one package."""
import ast
from hashlib import sha256
import json
from pathlib import Path
import sys

here = Path(__file__).parent
repo = here.parent
bridge = Path("O:/BKL046-MARS-ZTF-V9-Orientation-Plan-Bridge-20261207")
bridge_pin = "ee2792a831a099b284217baa3d0d9a1f354ae7805142e6010bf7cec02dcd4eea"
override_names = {"canale_osservatore_sonda.py", "dispatcher_sonda.py", "emittente_sonda.py",
                  "preflight_autorita.py"}
node_members = {"ponte-sonda.cjs", "autorita-sonda.cjs", "consumo-sonda.cjs", "verifica-osservazione-sonda.cjs"}


def freeze(target):
    raw = (bridge/"manifest.json").read_bytes()
    if sha256(raw).hexdigest() != bridge_pin:
        raise ValueError("BRIDGE_MANIFEST_PIN")
    bundle = {}
    for item in json.loads(raw)["files"]:
        if not item["file"].startswith("probe/"):
            continue
        leaf = Path(item["file"]).name
        payload = (bridge/"probe"/leaf).read_bytes()
        if sha256(payload).hexdigest() != item["sha256"] or len(payload) != item["bytes"]:
            raise ValueError(leaf)
        bundle[leaf] = payload
    for name in override_names:
        bundle[name] = (here/name).read_bytes()
    bundle["ingresso_servizio.py"] = (repo/"BKL046-MARS-ZTF-V9-Ingresso-SCM-20261208"/"ingresso_servizio.py").read_bytes()

    required = set(node_members)
    pending = {"dispatcher_sonda.py", "dpapi-precedente.py"}
    while pending:
        leaf = pending.pop()
        if leaf in required:
            continue
        required.add(leaf)
        tree = ast.parse(bundle[leaf], filename=leaf)
        for node in ast.walk(tree):
            modules = ([node.module] if isinstance(node, ast.ImportFrom) else
                       [name.name for name in node.names] if isinstance(node, ast.Import) else [])
            for module in modules:
                if module:
                    dependency = module.partition(".")[0]+".py"
                    if dependency in bundle and dependency not in required:
                        pending.add(dependency)

    (target/"probe").mkdir(parents=True)
    records = []
    for leaf in sorted(required):
        payload = bundle[leaf]
        (target/"probe"/leaf).write_bytes(payload)
        records.append(dict(file="probe/"+leaf, bytes=len(payload), sha256=sha256(payload).hexdigest()))
    packet = json.dumps(dict(schema="ZTF_ORIENTATION_SCM_PACKAGE_V1", files=records),
                        sort_keys=True, separators=(",",":")).encode("ascii")
    (target/"manifest-scm.json").write_bytes(packet)
    return dict(manifestSha256=sha256(packet).hexdigest(), files=len(records))


if __name__ == "__main__":
    print(json.dumps(freeze(Path(sys.argv[1]))))
