"""Reconcile diffuse morphologies and observed contrast tests to the BKL-046 ledger."""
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


def encode(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2,
                       allow_nan=False) + "\n").encode()


def consolidate(base, destination):
    sources = json.loads((base / "fonti.json").read_bytes())
    documents = {}
    for key, (_, _, expected) in sources.items():
        raw = (base / "fonti" / (key + ".json")).read_bytes()
        require(digest(raw) == expected, "SOURCE_PIN:" + key)
        documents[key] = json.loads(raw)
    parent = documents["knowledge"]
    previous = documents["ledger"]
    ledger = deepcopy(previous)
    coverage = dict(criteria=14521, ownerCriteriaOpen=19, requirements=4920,
                    scientificAxesOpen=25, scientificClosures=0, scientificFamiliesOpen=7)
    axes = {row["id"]: row for row in ledger["axes"]}
    owners = {row["id"]: row for row in ledger["ownerCriteria"]}
    require(parent["schema"] == "BKL046_KNOWLEDGE_ADDENDUM_V309"
            and ledger["schema"] == "BKL046_RESIDUAL_LEDGER_V309"
            and ledger["knowledgeSha256"] == sources["knowledge"][2]
            and ledger["coverage"] == coverage and len(axes) == len(ledger["axes"]) == 25
            and len({key.split("/")[0] for key in axes}) == 7
            and all(row["open"] for row in axes.values())
            and len(owners) == len(ledger["ownerCriteria"]) == 19
            and all(row["status"] == "NOT_YET_SATISFIED" for row in owners.values())
            and not ledger["completeGithubTransferVerified"] and not ledger["finalKnowledgeAccepted"],
            "PARENT_SCOPE")
    analytic, muse, observed = (documents[k] for k in ("analytic", "muse", "observed"))
    require(all(report["nativeExecutions"] == report["scientificClosures"] == 0
                for report in (analytic, muse, observed)) and analytic["originalMorphologyReplayed"]
            and analytic["heldCohortsFixed"] and muse["normalizesObservedMorphologies"]
            and not muse["usesPhysicalCrossInstrumentScale"] and observed["noSyntheticSignalAdded"]
            and not observed["absoluteTruthAvailable"]
            and observed["heldNightMaskIndependenceChecked"], "DIFFUSE_TRANSFER_SCOPE")
    rules = ("unmasked", "twoOfThree", "threeOfThree")
    expected = {"Cygnus": (48, 1, 8, 6, 1, 5), "M20": (32, 4, 0, 4, 0, 0),
                "Orion": (32, 0, 4, 4, 4, 0)}
    require(all(set(report["fields"]) == set(expected)
                for report in (analytic, muse, observed)), "FIELD_ROSTER")
    require({k: (v["state"], v["commonPixels"], v["candidate"]) for k,v in muse["templates"].items()}
            == {"3": ("READY", 441, 11), "5": ("READY", 441, 16)}, "MUSE_SUPPORT")

    def index(rows, columns):
        paired = {tuple(r[k] for k in columns): r for r in rows if r["state"] == "MEASURED"}
        require(len(paired) == sum(r["state"] == "MEASURED" for r in rows), "DUPLICATE_ROW")
        return paired

    result = {}
    for field, counts in expected.items():
        analytic_field = analytic["fields"][field]
        cohorts = analytic_field["profiles"]
        before = index(cohorts["ellipse30"]["rows"], ("positionWidth", "amplitude", "night"))
        after = index(cohorts["ellipse120"]["rows"], ("positionWidth", "amplitude", "night"))
        common = set(before) & set(after)
        changes = [(before[k]["rules"]["threeOfThree"]["jointAndOffset"],
                    after[k]["rules"]["threeOfThree"]["jointAndOffset"]) for k in common]
        gained, lost = sum(y and not x for x,y in changes), sum(x and not y for x,y in changes)
        require((len(common), gained, lost) == counts[:3], "ANALYTIC_ROTATION:" + field)
        source_rows = muse["fields"][field]
        require(set(source_rows) == {"r3-A785", "r3-A818", "r5-A785", "r5-A818"}, "MUSE_TEMPLATES")
        muse_counts, gains_by_template = {}, []
        for label, block in source_rows.items():
            rows = index(block["rows"], ("location", "amplitude", "night"))
            require(len(rows) == block["measured"] and len(block["rows"]) == 16, "MUSE_ROWS")
            measured = {rule: sum(r["rules"][rule]["jointAndOffset"] for r in rows.values()) for rule in rules}
            require(measured == block["counts"], "MUSE_COUNTS")
            gains = {key for key, r in rows.items() if r["rules"]["threeOfThree"]["jointAndOffset"]
                     and not r["rules"]["unmasked"]["jointAndOffset"]}
            if field == "Cygnus":
                require((len(rows), measured["unmasked"], measured["threeOfThree"], len(gains))
                        == (16, 8, 12, 4) and all(k[:2] == ("commonLowX", 16) for k in gains), "MUSE_CYGNUS")
            gains_by_template.append(gains)
            muse_counts[label] = dict(measured=len(rows), excluded=block["rejected"], counts=measured)
        require(all(g == gains_by_template[0] for g in gains_by_template), "MUSE_GAINS_BY_NIGHT")
        comparison = observed["fields"][field]
        rows = [r for r in comparison["cases"] if r["state"] == "MEASURED"]
        require(len(rows) == comparison["measured"] and len(comparison["observedNights"]) == 4,
                "OBSERVED_SUPPORT")
        delta = [r["scores"]["threeOfThree"]["pairAbsContrastDifferenceMedian"]
                 - r["scores"]["unmasked"]["pairAbsContrastDifferenceMedian"] for r in rows]
        improve, worsen = sum(v < -1e-12 for v in delta), sum(v > 1e-12 for v in delta)
        require((len(rows), improve, worsen) == counts[3:], "OBSERVED_CONTRAST")
        result[field] = dict(analyticRotation=dict(paired=len(common), gained=gained, lost=lost),
                             observedMUSEInjection=muse_counts,
                             directObservedZTF=dict(photometricallyScaled=True, apertures=len(rows),
                                 excluded=comparison["rejected"], improved=improve, worsened=worsen,
                                 unchanged=len(rows)-improve-worsen))
    dependencies = parent["dependencies"]
    limits = [
        "Rotation tests use synthetic profiles, frozen observations and data-dependent aperture support.",
        "H-alpha templates are derived from paired MUSE images, normalized and rescaled for injection.",
        "Real ZTF residual contrasts have no absolute diffuse-flux truth and depend on photometric scaling.",
        "Neither repeated injections nor the masked and unmasked residuals determine native performance.",
    ]
    knowledge = encode(dict(
        schema="BKL046_KNOWLEDGE_ADDENDUM_V310", baseVersion=parent["baseVersion"],
        parentSha256=sources["knowledge"][2], delivery=parent["delivery"],
        finalKnowledgeAccepted=False, scientificClosures=0, dependencies=dependencies,
        additions=dict(diffuseMorphologyTransfer=result, limits=limits)))
    links = {"DIFFUSE_BACKGROUND/1": ["analytic", "muse", "observed"],
             "DIFFUSE_BACKGROUND/3": ["analytic", "muse", "observed"]}
    for key, references in links.items():
        axis = axes[key]
        require("additionalEvidenceV310" not in axis, "IMMUTABLE_LINK")
        axis["additionalEvidenceV310"] = dict(references=references, statusChanged=False)
    keys = ("schema", "previousLedgerSha256", "knowledgeSha256", "scientificClosuresAdded")
    ledger.update(schema="BKL046_RESIDUAL_LEDGER_V310", previousLedgerSha256=sources["ledger"][2],
                  knowledgeSha256=digest(knowledge), scientificClosuresAdded=0,
                  reconciliationV310=dict(sources=sources, criteriaSupplemented=sorted(links),
                                          dependencies=dependencies))
    reverse = deepcopy(ledger)
    for row in reverse["axes"]:
        if row["id"] in links:
            del row["additionalEvidenceV310"]
    del reverse["reconciliationV310"]
    for key in keys:
        reverse[key] = previous[key]
    require(reverse == previous, "UNSCOPED_CHANGE")
    destination.mkdir()
    for name, value in (("conoscenza-v310.json", knowledge),
                        ("rendiconto-v310.json", encode(ledger))):
        with (destination / name).open("xb") as stream:
            stream.write(value)
        print(name, digest(value))


if __name__ == "__main__":
    consolidate(Path(sys.argv[1]), Path(sys.argv[2]))
