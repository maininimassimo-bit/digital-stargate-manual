from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

root = Path(__file__).resolve().parent
mirror = Path("U:/coordinatore-r4-bkl046")
archive = root.name + ".zip"
leaves = ("README.md","archivia.py","misura.py","protocollo.json","riscontro.json","registra.py","riscontro-astrometria.json")

def replay(raw):
    with ZipFile(BytesIO(raw)) as z:
        assert sorted(z.namelist()) == sorted(leaves) and z.testzip() is None
        assert all(z.read(name) == (root / name).read_bytes() for name in leaves)
        r = json.loads(z.read("riscontro.json"))
        assert r["protocolSha256"] == sha256(z.read("protocollo.json")).hexdigest()
        p = json.loads(z.read("protocollo.json"))
        astro = json.loads(z.read("riscontro-astrometria.json"))
        assert astro["protocolSha256"] == p["fprQualitySha"]
        assert astro["chipExposurePasses"] == astro["total"] == r["registeredChips"] == 6
        assert r["previouslyShortCleanPairs"] == len(r["records"]) == 6 and r["qualifiedPairs"]==1
        good = [entry for entry in r["records"] if any(
            x.get("withinFive",False) for x in entry["secondReferences"].values())]
        assert len(good)==1 and good[0]["adcPair"]==[7,7]
        accepted=good[0]["secondReferences"]["ibla02t1q"]
        assert accepted["centroidSeparationArcsec"] <= p["maximumCentroidOffsetArcsec"]
        assert accepted["commonSupport"] >= p["supportAtLeast"]
        assert len(accepted["backgrounds"]) == 2 and all(
            abs(x["symmetricDifferencePct"]) <= p["maximumFluxDifference"] for x in accepted["backgrounds"])
        assert r["nativeRuns"] == r["scientificClosures"] == 0
        return dict(qualifiedPairs=1,candidatePairs=6,registeredChips=6,scientificClosures=0)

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
