"""Reconcile the A826 paired-window protocol and disjoint stellar registration evidence."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha1, sha256
import json
from pathlib import Path
import sys
from urllib.request import build_opener, ProxyHandler, Request

HEAD = "6ef8344da176b8fb9b0df43641a64383915297d1"
RAW = "https://raw.githubusercontent.com/maininimassimo-bit/digital-stargate-manual"
MATRIX = "docs/project/bkl046-matrice-chiusura-riscontri-v38-20261206/matrice.json"
P = "docs/project/"
INPUTS = {
    "previous": ("docs/dsg-conoscenza-bkl046-bkl051-v76-20261206/conoscenza.json",
                 "9898c076985c9e127c0cffbc6c4e6fa280af6c47a981b80083f51ab3617571b6"),
    "matrix": (P+"bkl046-matrice-chiusura-riscontri-v37-20261206/matrice.json",
               "461446b8dacdcb248a7ecc9fe021968c1d1a3d561603d54fe9459b5db296ba98"),
    "readback": (P+"bkl046-rilettura-dipendenze-v76-20261206/riscontro.json",
                 "b4b9da476ba4eb182dac681a1f03625afaadc8618568882175c58bcee0af1c63"),
    "m42": (P+"bkl046-cfa-m42-square-registrazione-disgiunta-20261206/riscontro.json",
            "062338dea9857c795820cf924a5f03ba2731957cbae9911d1878b8d7020433a4"),
    "ic1805": (P+"bkl046-cfa-ic1805-square-registrazione-disgiunta-20261206/riscontro-centroidi-verificato.json",
              "9826e5b3cbd0e87d83e35e570a4c413878c191d0a78c5f5e5bd92ac308aa9e76"),
    "separation": (P+"bkl046-a826-scipost-separazione-finestra-20261206/riscontro-verificato.json",
                   "0eec270267314bd6d0cb52bfff3ae36740500651f5a86a0e1a0ebb741b1b1846"),
    "historicalControl": (P+"bkl046-a826-confronto-integrale-finestra-20261206/riscontro.json",
                         "439e513029d7006a0bca5f8b10f887cd8839f9d48c802332ecb84f4597489109"),
    "package": (P+"bkl046-a826-pacchetto-finestra-singola-20261206/riscontro-Cube-verificato.json",
                "fba9b3dfdce469b6fb54fcd6328d6888edcbbb5410fc51444bd3d2ae03e7fda1"),
    "runtime": (P+"bkl046-a826-runtime-finestra-singola-20261206/runtime.json",
                "ee863a5831ac1d061fcca1bb423ce29eb79825913a23e90a669181bdf6ac4ade"),
    "execution": (P+"bkl046-a826-esecutore-finestra-singola-20261206/collaudo.json",
                  "41e38119b35b42553b4d20b4b7d0835f464dcfde28ced8bc723ace4568b47cde"),
    "pairing": (P+"bkl046-a826-confronto-ricevute-oh-20261206/collaudo.json",
                "49e8eda21c843bd88ba4ab8a76473b185ff72948962458657fdbc5eb5fc3c41b"),
}


def pin(path, raw):
    return {"path": path, "gitBlob": sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest(),
            "length": len(raw), "sha256": sha256(raw).hexdigest()}


def load(item):
    path, expected = item
    req = Request(f"{RAW}/{HEAD}/{path}", headers={"User-Agent":"DigitalStarGate-knowledge-v77"})
    with build_opener(ProxyHandler({})).open(req, timeout=20) as res:
        data = res.read(1000001)
    info = pin(path, data)
    if len(data) > 1000000 or info["sha256"] != expected:
        raise ValueError(f"{path}: exact snapshot differs")
    return info, json.loads(data)


def encode(value):
    return (json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False)+"\n").encode()


def axis(key, evidence, domain, observed, remaining):
    return dict(axis=key, reviewedEvidence=evidence, measuredDomain=domain, supported=observed,
                remaining=remaining, reviewScope="Riscontro riproducibile nel dominio dichiarato. Criterio ancora aperto.")


def stars(report):
    return {band: {key: values[key] for key in ("compared","signFlips","maxAbsoluteChangePercentagePoints")}
            for band, values in sorted(report["results"].items())}


def main(directory):
    with ThreadPoolExecutor(max_workers=6) as pool:
        sources = dict(zip(INPUTS, pool.map(load, INPUTS.values()), strict=True))
    pins = {k:v[0] for k,v in sources.items()}
    content = {k:v[1] for k,v in sources.items()}
    knowledge, matrix = content["previous"], content["matrix"]
    assert matrix["schema"] == "BKL046_CLOSURE_MATRIX_IMPLEMENTATION_AUDIT_20261206_V37"
    assert knowledge["annexedClosureMatrix"] == pins["matrix"]
    assert [len(matrix[k]) for k in ("families","openAxes","openOwnerCriteria")] == [7,25,19]
    assert all(row["open"] for row in matrix["openAxes"])
    assert matrix["criteriaPromoted"] == matrix["scientificClosures"] == 0
    assert knowledge["establishedScientificClosuresByTheseRecords"] == 0
    assert knowledge["BKL051"]["canonicalAdmission"] is False
    readback = content["readback"]
    assert readback["dependencies"] == readback["exactVerified"] == readback["publicSnapshotMatches"] == 209

    m42, ic1805 = content["m42"], content["ic1805"]
    assert (m42["frames"], m42["darkFrames"], m42["heldSources"]) == (16,6,24)
    assert (ic1805["attemptedFrames"], ic1805["qualifiedFrames"], ic1805["darkFrames"]) == (38,10,17)
    assert all(not x["pixInsightStarted"] and x["scientificClosures"] == 0 for x in (m42,ic1805))
    mstars, istars = stars(m42), stars(ic1805)
    assert [mstars[b]["compared"] for b in "RGB"] == [23,24,23]
    assert [mstars[b]["signFlips"] for b in "RGB"] == [6,10,8]
    assert [istars[b]["compared"] for b in "RGB"] == [2,13,2]
    assert istars["G"]["signFlips"] == 4

    selected = ("separation","historicalControl","package","runtime","execution","pairing")
    separation, historic, package, runtime, runner, pairing = [content[k] for k in selected]
    control = historic["historicalFullVsItsOwnSlice"]
    assert separation["wholeTableLoadPrecedesRestriction"] and not separation["candidateGuestExecuted"]
    assert control["directSourcePlaneIndexes"] == list(range(1573,1578))
    assert control["dataStatAndSupportExactlyEqual"] and not historic["regeneratedCubeUsed"]
    options = package["accepted"]["recipeOptions"]
    assert "--format=Cube" in options and "--format=sdpCube" not in options
    assert runtime["recipeOptions"]["format"]["values"] == ["Cube","Euro3D","xCube","xEuro3D"]
    assert not runtime["installedIdentityChecked"] and not runtime["recipeExecuted"]
    assert package["fixtureSynthetic"] and not package["nativeRecipeExecuted"]
    assert runner["synthetic"] and not runner["recipeExecuted"] and len(runner["cases"]) == 6
    assert pairing["synthetic"] and not pairing["recipeExecuted"]
    assert len(pairing["checks"]) == 7 and all(pairing["checks"].values())

    stellar = [pins[n] for n in ("m42","ic1805")]
    oh = [pins[n] for n in selected]
    matrix["evidenceByAxis"].extend([
        axis("CFA_DITHER_DRIZZLE/2", stellar,
             "Coordinate di addestramento e sorgenti di confronto disgiunte. Aperture su supporto comune per entrambi i pixfrac e le due stime dei centri.",
             "Massimo scarto della sensibilità 2,633 punti percentuali su M42. Su IC 1805 verde 1,177 punti e quattro inversioni su tredici confronti.",
             "Ampliare il supporto rosso e blu di IC 1805, misurare gli effetti del ricampionamento completo e qualificare gli esiti nelle pipeline native."),
        axis("FILTER_COLOR/4", oh,
             "Controllo storico del confronto OH sul cubo ESO e il proprio ritaglio. Pacchetto, esecutore e riscontro accoppiato collaudati con fixture.",
             "Cinque piani storici coincidono. La ricetta separata usa Cube con un margine spettrale di 3,125 Å per lato e confronta DATA, STAT, supporto e DQ.",
             "Completare una posa integrale, ricostruire la finestra dalla sua tabella ridotta e confrontare le uscite reali vincolate ai medesimi ingressi."),
    ])
    matrix.update(schema="BKL046_CLOSURE_MATRIX_IMPLEMENTATION_AUDIT_20261206_V38",
                  previousClosureMatrix=pins["matrix"], githubReadBackTip=HEAD, latestKnowledgeReconciliation=pins["previous"])
    mbytes = encode(matrix)
    knowledge["annexedClosureMatrix"] = pin(MATRIX, mbytes)
    k46 = knowledge["BKL046"]
    k46["publicReadbackAnonymousV76"] = {"evidence": pins["readback"], "verifiedPins":209}
    k46["squareDisjointStellarRegistration"] = {
        "evidence": stellar, "m42": {"rawFrames":m42["frames"], "darkFrames":m42["darkFrames"], "bands":mstars},
        "ic1805": {"attemptedFrames":ic1805["attemptedFrames"], "qualifiedFrames":ic1805["qualifiedFrames"],
                   "darkFrames":ic1805["darkFrames"], "bands":istars},
        "nativePixInsightQualification":False, "scientificClosure":False,
    }
    k46["museA826OhSamePoseComparison"] = {
        "evidence":oh, "historicalControlCubePlanes":control["directSourcePlaneIndexes"],
        "historicalControlExact":True, "candidateRecipe":"muse_scipost_make_cube", "candidateOptions":options,
        "packageReceiverFixtureMembers":package["receiverFixture"]["checkedMembers"],
        "executionFixtureScenarios":len(runner["cases"]), "pairingFixtureChecks":len(pairing["checks"]),
        "actualPairedRegeneratedProductsCompared":False, "scientificEquivalenceVerified":False, "scientificClosure":False,
    }
    knowledge.update(schema="DSG_BKL046_BKL051_PUBLIC_KNOWLEDGE_V77", inputHeadCommit=HEAD,
                     evidence=[knowledge["annexedClosureMatrix"], *pins.values()])
    directory.mkdir()
    for name,payload in (("matrice.json",mbytes),("conoscenza.json",encode(knowledge))):
        with (directory/name).open("xb") as file:
            file.write(payload)
        print(name,sha256(payload).hexdigest(),flush=True)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
