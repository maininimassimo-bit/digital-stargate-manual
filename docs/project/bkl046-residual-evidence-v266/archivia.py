from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

root = Path(__file__).resolve().parent
mirror = Path("U:/coordinatore-r4-bkl046")
archive = root.name + ".zip"
leaves = ("README.md","archivia.py","misura.py","protocollo.json","riscontro.json","manifest.json","varianti.json","crea-seed.py","run-flt.sh","custodia-ingressi.json","calacs-events.txt")

def replay(raw):
    with ZipFile(BytesIO(raw)) as z:
        assert sorted(z.namelist()) == sorted(leaves) and z.testzip() is None
        assert all(z.read(name) == (root / name).read_bytes() for name in leaves)
        r = json.loads(z.read("riscontro.json"))
        assert r["protocolSha256"] == sha256(z.read("protocollo.json")).hexdigest()
        assert r["calibrationCompleted"] and len(r["exposures"]) == 8
        assert r["nativePixInsightRuns"] == r["scientificClosures"] == 0
        assert len(r["cases"]) == 64 and sum(x["counterfactual"] for x in r["cases"]) == 14
        assert sorted(x["code"] for x in r["exposures"]) == [0]*8
        assert b"FLT_SEED_VERIFIED" in z.read("calacs-events.txt")
        used = [x for x in r["cases"] if x["counterfactual"] and x["status"] == "MEASURED"]
        assert len(used) == r["counterfactualFreshMeasured"]
        assert r["counterfactualWithinTolerance"] == sum(
            x["measurement"]["withinFivePctBothBackgrounds"] for x in used)
        return dict(calibratedExposures=8, registeredCases=64,
                    counterfactualFreshMeasured=len(used),
                    counterfactualWithinTolerance=r["counterfactualWithinTolerance"],
                    scientificClosures=0)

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
