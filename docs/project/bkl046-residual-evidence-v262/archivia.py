from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

root = Path(__file__).resolve().parent
mirror = Path("U:/coordinatore-r4-bkl046")
archive = root.name + ".zip"
leaves = ("README.md","archivia.py","misura.py","protocollo.json","riscontro.json","riscontro-base.json","replay.json")

def replay(raw):
    with ZipFile(BytesIO(raw)) as z:
        assert sorted(z.namelist()) == sorted(leaves) and z.testzip() is None
        assert all(z.read(name) == (root / name).read_bytes() for name in leaves)
        r = json.loads(z.read("riscontro.json"))
        previous = json.loads(z.read("riscontro-base.json"))
        assert z.read("replay.json") == z.read("riscontro.json")
        assert r["protocolSha256"] == sha256(z.read("protocollo.json")).hexdigest()
        primary, secondary = r["results"]
        assert [x["supportPixels"] for x in r["results"]] == [316,303]
        assert primary["coverageAccepted"] and not secondary["coverageAccepted"]
        passes = {}
        for result in r["results"]:
            for case in result["cases"]:
                items = [v for v in case["values"] if v["method"] == "WING_APERTURE_TRANSFER"]
                if result is primary and case["mode"] == "WING_SUBPIXEL":
                    assert [v["annulus"] for v in items] == [[5,8],[8,10],[5,10]]
                    for item in items:
                        key = "-".join(map(str,item["annulus"]))
                        passes[key] = passes.get(key,0) + int(item["withinFivePercent"])
                case["values"] = [v for v in case["values"] if v["method"] != "WING_APERTURE_TRANSFER"]
        assert r["results"] == previous["results"] and passes == {"5-8":2,"8-10":0,"5-10":2}
        assert r["nativeExecutions"] == r["scientificClosures"] == 0
        return dict(passingPrimaryExchanges=passes, scientificClosures=0)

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
