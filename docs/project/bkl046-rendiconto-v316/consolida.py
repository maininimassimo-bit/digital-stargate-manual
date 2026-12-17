"""Reconcile M20 diffuse-background controls against the v315 residual ledger."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import sys


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def digest(raw):
    return sha256(raw).hexdigest()


def encode(record):
    return (json.dumps(record, sort_keys=True, indent=2, allow_nan=False,
                       ensure_ascii=False) + "\n").encode()


def consolidate(base, destination):
    sources = json.loads((base / "fonti.json").read_bytes())
    documents = {}
    for key, (_, _, pin) in sources.items():
        raw = (base / "fonti" / (key + ".json")).read_bytes()
        require(digest(raw) == pin, "SOURCE_PIN:" + key)
        documents[key] = json.loads(raw)
    parent, previous = documents["knowledge"], documents["ledger"]
    coverage = dict(criteria=14521, ownerCriteriaOpen=19, requirements=4920,
                    scientificAxesOpen=25, scientificClosures=0, scientificFamiliesOpen=7)
    axes = {row["id"]: row for row in previous["axes"]}
    owners = {row["id"]: row for row in previous["ownerCriteria"]}
    require(parent["schema"] == "BKL046_KNOWLEDGE_ADDENDUM_V315"
            and previous["schema"] == "BKL046_RESIDUAL_LEDGER_V315"
            and previous["knowledgeSha256"] == sources["knowledge"][2]
            and previous["coverage"] == coverage
            and len(axes) == len(previous["axes"]) == 25
            and len({key.split("/")[0] for key in axes}) == 7
            and all(row["open"] for row in axes.values())
            and len(owners) == len(previous["ownerCriteria"]) == 19
            and all(row["status"] == "NOT_YET_SATISFIED" for row in owners.values())
            and not previous["completeGithubTransferVerified"]
            and not previous["finalKnowledgeAccepted"], "PARENT_SCOPE")

    astrometry, translation, common, response = (documents[k] for k in
        ("astrometry", "translations", "commonSky", "response"))
    require(all(x["nativeExecutions"] == x["scientificClosures"] == 0
                for x in (astrometry, translation, common)), "EVIDENCE_SCOPE")
    stars = astrometry["result"]
    shifts = translation["evidence"]
    sky = common["result"]
    require(len(stars["stars"]) == 111 and len(stars["nightStatistics"]) == 4
            and len(shifts["cases"]) == len(sky["cases"]) == 6
            and set(shifts["cases"]) == set(sky["cases"])
            and shifts["commonCells"] == 492 and translation["identicalSupportForEveryShift"]
            and sky["shassaPixels"] == 374 and common["oneSamplePerNativeShassaPixel"]
            and common["estimatePlanesOnOtherQuadrants"] and not common["absoluteCrossBandFluxQualified"],
            "COMMON_SUPPORT")

    stellar = {night: row["medianSeparation"] for night, row in stars["nightStatistics"].items()}
    shifted = {key: item["scores"]["heldQuadrant"]["betterTranslations"] for key, item in shifts["cases"].items()}
    ranks = {key: {pair: score["rank"] for pair, score in item["scores"]["heldQuadrant"].items()}
             for key, item in sky["cases"].items()}
    alpha = [row for row in response["rows"] if row["line"] == "Halpha"]
    require(max(stellar.values()) < .33
            and all(0 < count <= 12 for count in shifted.values())
            and {(r["velocityKmS"], r["slopeF_lambda"]) for r in alpha}
                == {(v, a) for v in (-100, 0, 100) for a in (-2, 0, 2)}
            and len(alpha) == 9 and all(0 < row["ztfToPs1"] < 1 for row in response["rows"]),
            "DISCRIMINATORS")
    nominal = next(row for row in alpha if row["velocityKmS"] == row["slopeF_lambda"] == 0)

    supplemental = {
        "DIFFUSE_BACKGROUND/1": ["astrometry", "translations", "commonSky", "response"],
        "DIFFUSE_BACKGROUND/3": ["translations", "commonSky"],
    }
    findings = dict(
        stellarMedianSeparationArcsecByNight=stellar, matchedStars=111,
        fixedSupportZtfCells=492, betterTranslationsByAperture=shifted,
        distinctShassaPixels=374, heldQuadrantRankByAperture=ranks,
        halphaZtfToPs1Range=[min(row["ztfToPs1"] for row in alpha), max(row["ztfToPs1"] for row in alpha)],
        halphaContrastPercentFor100Angstrom={k: v["100"] for k, v in nominal["lineToContinuumPercent"].items()},
        limits=[
            "Matched stellar offsets do not support applying the diffuse translations as a WCS correction.",
            "The tested reference passbands predict weaker relative H-alpha contrast in ZTF r.",
            "The shared sky measures relative morphology. Spatially overlapping SHASSA samples, continuum, sky and exposure-specific throughput are unresolved.",
        ],
        nextTest="Use independent red continuum or off-line spectral support, match angular response and bound additive sky and throughput before freezing held-out native controls.",
    )
    knowledge = encode(dict(schema="BKL046_KNOWLEDGE_ADDENDUM_V316",
                            baseVersion=parent["baseVersion"], parentSha256=sources["knowledge"][2],
                            delivery=parent["delivery"], dependencies=parent["dependencies"],
                            scientificClosures=0, finalKnowledgeAccepted=False,
                            additions=dict(m20DiffuseBackground=findings)))
    ledger = deepcopy(previous)
    for axis in ledger["axes"]:
        if axis["id"] in supplemental:
            require("additionalEvidenceV316" not in axis, "EXISTING_EVIDENCE")
            axis["additionalEvidenceV316"] = dict(references=supplemental[axis["id"]], statusChanged=False)
    ledger.update(schema="BKL046_RESIDUAL_LEDGER_V316", previousLedgerSha256=sources["ledger"][2],
                  knowledgeSha256=digest(knowledge), scientificClosuresAdded=0,
                  reconciliationV316=dict(sources=sources, criteriaSupplemented=list(supplemental),
                                          dependencies=parent["dependencies"]))
    reverse = deepcopy(ledger)
    for axis in reverse["axes"]:
        if axis["id"] in supplemental:
            del axis["additionalEvidenceV316"]
    del reverse["reconciliationV316"]
    for key in ("schema", "previousLedgerSha256", "knowledgeSha256", "scientificClosuresAdded"):
        reverse[key] = previous[key]
    require(reverse == previous, "UNSCOPED_CHANGE")
    destination.mkdir()
    for name, raw in (("conoscenza-v316.json", knowledge), ("rendiconto-v316.json", encode(ledger))):
        with (destination / name).open("xb") as stream:
            stream.write(raw)
        print(name, digest(raw))


if __name__ == "__main__":
    consolidate(Path(sys.argv[1]), Path(sys.argv[2]))
