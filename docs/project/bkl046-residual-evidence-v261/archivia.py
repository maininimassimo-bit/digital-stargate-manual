from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

root = Path(__file__).resolve().parent
mirror = Path("U:/coordinatore-r4-bkl046")
archive = root.name + ".zip"
leaves = ("README.md","archivia.py","misura.py","protocollo.json","riscontro.json","riscontro-v260.json","replay.json")

def replay(raw):
    with ZipFile(BytesIO(raw)) as z:
        assert sorted(z.namelist()) == sorted(leaves) and z.testzip() is None
        assert all(z.read(name) == (root / name).read_bytes() for name in leaves)
        r = json.loads(z.read("riscontro.json"))
        previous = json.loads(z.read("riscontro-v260.json"))
        assert z.read("replay.json") == z.read("riscontro.json")
        assert r["programSha256"] == sha256(z.read("misura.py")).hexdigest()
        assert r["protocolSha256"] == sha256(z.read("protocollo.json")).hexdigest()
        assert all(r[key] == previous[key] for key in ("groups","matchedGroups","referenceFrames"))
        pairs = [row for row in r["sameSourceGroups"] if row["parity"] == "all"]
        assert [row["commonEvents"] for row in pairs] == [12982,7052]
        assert all(row["bilinearMedianAbs"] > row["nearestMedianAbs"] for row in pairs)
        assert all(len(row["perHoldout"]) == 15 and all(
            h["samples"] > 0 and h["medianAbsDifference"] > 0 for h in row["perHoldout"]) for row in pairs)
        assert r["nativeExecutions"] == r["scientificClosures"] == 0
        return dict(priorRowsIdentical=len(r["groups"]), pairedEvents=sum(row["commonEvents"] for row in pairs), scientificClosures=0)

if __name__ == "__main__":
    with ZipFile(root / archive, "x") as z:
        for name in sorted(leaves):
            z.writestr(ZipInfo(name), (root / name).read_bytes(), compress_type=ZIP_DEFLATED, compresslevel=9)
    raw = (root / archive).read_bytes()
    summary = dict(replay(raw), archiveSha256=sha256(raw).hexdigest())
    with (mirror / archive).open("xb") as out:
        out.write(raw)
    assert (mirror / archive).read_bytes() == raw
    with (root / "verifica.json").open("x", encoding="utf-8") as out:
        print(json.dumps(summary, indent=2, sort_keys=True), file=out)
    print(json.dumps(summary))
