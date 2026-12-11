from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

root = Path(__file__).resolve().parent
mirror = Path("U:/coordinatore-r4-bkl046")
archive = root.name + ".zip"
leaves = ("README.md","archivia.py","misura.py","protocollo.json","riscontro.json","replay.json")

def replay(raw):
    with ZipFile(BytesIO(raw)) as z:
        assert sorted(z.namelist()) == sorted(leaves) and z.testzip() is None
        assert all(z.read(name) == (root / name).read_bytes() for name in leaves)
        r = json.loads(z.read("riscontro.json"))
        assert z.read("replay.json") == z.read("riscontro.json")
        assert r["protocolSha256"] == sha256(z.read("protocollo.json")).hexdigest()
        assert (r["originalCases"], r["originalMeasured"], r["originalExcluded"]) == (64,41,23)
        assert r["originalReportReproduced"] and r["nativeRuns"] == r["scientificClosures"] == 0
        assert len(r["cases"]) == r["excludedWith4096"] == 14
        assert all(x["remainsHistoricallyExcluded"] and x["original"]["cr4096InAperture"] > 0
                   and x["original"]["status"] == "INSUFFICIENT_SUPPORT" for x in r["cases"])
        recovered = [x["recomputed"] for x in r["cases"] if x["recomputed"]["status"] == "MEASURED"]
        assert len(recovered) == r["candidateSupportChanges"]
        assert sum(x["withinFivePctBothBackgrounds"] for x in recovered) == r["candidateWithinTolerance"]
        assert r["candidateWithinTolerance"] + r["candidateOutsideTolerance"] == len(recovered)
        return dict(counterfactualMeasured=len(recovered), counterfactualPassing=r["candidateWithinTolerance"],
                    excludedWith4096=14, scientificClosures=0)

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
