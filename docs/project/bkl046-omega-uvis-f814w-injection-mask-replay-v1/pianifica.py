from hashlib import sha256
from itertools import product
import json
from pathlib import Path

base = Path(__file__).resolve().parent
source = Path(r"O:\BKL046-Omega-veto-iniezioni-v1")
def read(name, pin):
    raw = (source / name).read_bytes()
    assert sha256(raw).hexdigest() == pin
    return json.loads(raw.decode("utf-8-sig"))

controls = read("riscontro.json", "837cee662f56a92b594c2767410e9ffc5d85b32198a0c00dbd99e1d057a78457")
protocol = read("protocollo.json", "598a19a4fddad388b54fa787e06a14f02aaa9d1e9d9a3ac42dd622a23d3bd148")
def order(row):
    return sha256(f"omega-fpr-injection-01/{row['extension']}/{row['xy']}".encode()).digest()

conditions = list(product(("transient", "persistent"), sorted(protocol["footprints"]),
                          protocol["amplitudesInOriginalCentralERR"]))
rows = sorted((r for r in controls["positions"] if r["frame"] == "idva07osq"), key=order)
assert len(rows) == 116 and len(conditions) == 32
plan = []
occupied = set()
for index, row in enumerate(rows):
    label, shape, amplitude = conditions[index % len(conditions)]
    local = row["frame"], row["extension"], row["xy"]
    peer = row["peer"], row["peerExtension"], row["peerXY"]
    assert peer[0] == "idva07owq"
    # Require disjoint neighborhoods including each matched comparison patch.
    for root, ext, (x, y) in (local, peer):
        patch = {(root, ext, x+dx, y+dy) for dx, dy in product(range(-2,3), repeat=2)}
        assert not occupied.intersection(patch)
        occupied.update(patch)
    plan.append(dict(id=index, frame=local[0], extension=local[1], xy=local[2],
                     peer=peer[0], peerExtension=peer[1], peerXY=peer[2], label=label,
                     footprint=shape, amplitude=amplitude, sigma=row["sigma"], four=row["four"],
                     samples=protocol["footprints"][shape]))
with (base / "iniezioni.json").open("x", encoding="utf8", newline="\n") as stream:
    stream.write(json.dumps(plan, sort_keys=True, separators=(",", ":")) + "\n")
