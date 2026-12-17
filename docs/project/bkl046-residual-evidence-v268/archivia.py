from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

root = Path(__file__).resolve().parent
mirror = Path("U:/coordinatore-r4-bkl046")
archive = root.name + ".zip"
leaves = ("README.md","archivia.py","misura.py","protocollo.json","riscontro.json","posizioni-ADC.py","protocollo-posizioni.json","riscontro-posizioni.json")

def replay(raw):
    with ZipFile(BytesIO(raw)) as z:
        assert sorted(z.namelist()) == sorted(leaves) and z.testzip() is None
        assert all(z.read(name) == (root / name).read_bytes() for name in leaves)
        r = json.loads(z.read("riscontro.json"))
        assert r["protocolSha256"] == sha256(z.read("protocollo.json")).hexdigest()
        r2=json.loads(z.read("riscontro-posizioni.json"))
        assert r2["protocolSha256"] == sha256(z.read("protocollo-posizioni.json")).hexdigest()
        assert r["baselineReproduced"] and r["knownSourceExposures"] == len(r["trials"]) == 892
        assert r["nativeRuns"] == r["scientificClosures"] == 0
        assert r["totalAdcPixels"]==sum(x["adc"] for x in r["exposures"])==309
        assert sum(x["adcNotFullWell"] for x in r["exposures"])==0
        assert all(not x["aperturesWithAdc"] for x in r["apertureAudit"])
        assert sum(r2["flaggedPixelCounts"].values())==309
        assert r2["unambiguousPairs"]==len(r2["matches"])==17 and r2["bothShortClean"]==0
        assert all(not x["support"]["idva07oqq"] and not x["bothShortClean"] for x in r2["matches"])
        one = sum(len(s)==1 and s[0]["clean"] for s in (x["support"]["ibla01eiq"] for x in r2["matches"]))
        assert one==6
        return dict(adcPixels=309,selectedAperturesWithAdc=0,repeatedGeometricPairs=17,
                    oneCleanShort=one,twoCleanShorts=0,scientificClosures=0)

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
