"""Append the M20 shared-visit omission study to the immutable residual ledger."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def encode(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2,
                       allow_nan=False) + "\n").encode()


def digest(raw):
    return sha256(raw).hexdigest()


def read_sources(base):
    sources = json.loads((base / "fonti.json").read_bytes())
    documents = {}
    for key, (_, _, pin) in sources.items():
        raw = (base / "fonti" / (key + ".json")).read_bytes()
        require(digest(raw) == pin, "SOURCE_PIN:" + key)
        documents[key] = json.loads(raw)
    return sources, documents


def consolidate(base, destination):
    sources, docs = read_sources(base)
    previous = docs["ledger"]
    parent = docs["knowledge"]
    study = docs["omissions"]
    require(previous["schema"] == "BKL046_RESIDUAL_LEDGER_V312"
            and parent["schema"] == "BKL046_KNOWLEDGE_ADDENDUM_V312"
            and previous["knowledgeSha256"] == sources["knowledge"][2]
            and previous["coverage"] == dict(criteria=14521, ownerCriteriaOpen=19,
                requirements=4920, scientificAxesOpen=25, scientificClosures=0, scientificFamiliesOpen=7)
            and not previous["completeGithubTransferVerified"]
            and not previous["finalKnowledgeAccepted"], "PARENT_SCOPE")
    script_pin = (base / "riproduzione.sha256").read_text().strip()
    script = base / "riproduzione" / "ometti.py"
    require(digest(script.read_bytes()) == script_pin, "REPLAY_SCRIPT_PIN")
    replay = runpy.run_path(str(script))["main"](base / "riproduzione" / "fonti")
    require(encode(replay) == (base / "fonti" / "omissions.json").read_bytes(), "OMISSION_REPLAY")
    require(study["schema"] == "BKL046_ZTF_M20_SHARED_PAIR_OMISSION_V1"
            and study["nativeExecutions"] == study["scientificClosures"] == 0, "STUDY_SCOPE")
    trials = study["leavePairsOut"]
    coverage = {count: [row for row in trials if len(row["omitted"]) == count] for count in (1, 2)}
    require({count: len(rows) for count, rows in coverage.items()} == {1: 5, 2: 10}
            and len({tuple(map(tuple, row["omitted"])) for row in trials}) == len(trials),
            "OMISSION_ROSTER")
    classes = {}
    for count, rows in coverage.items():
        outcomes = {}
        for mode, metrics in study["summary"][str(count)].items():
            outcomes[mode] = {}
            for metric, declared in metrics.items():
                favorable = majority = fewer = 0
                for row in rows:
                    blocked = row["outcomes"]["blocked"][mode][metric]
                    interleaved = row["outcomes"]["interleaved"][mode][metric]
                    require(blocked["comparisons"] == interleaved["comparisons"] == 4*(5-count)
                            and row["retained"] == 5-count, "MATCHED_SCOPE")
                    favorable += interleaved["improved"] > blocked["improved"]
                    fewer += interleaved["improved"] < blocked["improved"]
                    majority += interleaved["improved"] * 2 > interleaved["comparisons"]
                require((favorable, fewer, majority) == (declared["interleavedWinsMore"],
                         declared["interleavedWinsFewer"], declared["interleavedAffineMajority"]),
                        "RECONCILE_ENDPOINT")
                outcomes[mode][metric] = dict(moreAffineImprovements=favorable,
                    fewerAffineImprovements=fewer, interleavedAffineMajority=majority)
        classes[str(count)] = dict(scenarios=len(rows), comparisonsPerScenario=4*(5-count), results=outcomes)
    knowledge = encode(dict(schema="BKL046_KNOWLEDGE_ADDENDUM_V313", baseVersion=parent["baseVersion"],
                            parentSha256=sources["knowledge"][2], delivery=parent["delivery"],
                            dependencies=parent["dependencies"], scientificClosures=0, finalKnowledgeAccepted=False,
                            additions=dict(m20SharedVisitOmissions=classes, limits=[
                                "Omissions are applied jointly to all folds and both partitions.",
                                "Overlapping omissions reuse the same field and per-pair fits.",
                                "The evidence informs robustness within M20; independent field and native acceptance remain open.",
                            ])))
    ledger = deepcopy(previous)
    scoped = [row for row in ledger["axes"] if row["id"] == "PSF_PIXEL/3"]
    require(len(scoped) == 1 and scoped[0]["open"] and "additionalEvidenceV313" not in scoped[0], "LEDGER_SCOPE")
    scoped[0]["additionalEvidenceV313"] = dict(references=["omissions"], statusChanged=False)
    ledger.update(schema="BKL046_RESIDUAL_LEDGER_V313", previousLedgerSha256=sources["ledger"][2],
                  knowledgeSha256=digest(knowledge), scientificClosuresAdded=0,
                  reconciliationV313=dict(sources=sources, criteriaSupplemented=["PSF_PIXEL/3"],
                      dependencies=parent["dependencies"]))
    reverse = deepcopy(ledger)
    for row in reverse["axes"]:
        if row["id"] == "PSF_PIXEL/3":
            del row["additionalEvidenceV313"]
    del reverse["reconciliationV313"]
    for key in ("schema", "previousLedgerSha256", "knowledgeSha256", "scientificClosuresAdded"):
        reverse[key] = previous[key]
    require(reverse == previous, "UNSCOPED_CHANGE")
    destination.mkdir()
    for name, raw in (("conoscenza-v313.json", knowledge), ("rendiconto-v313.json", encode(ledger))):
        with (destination / name).open("xb") as stream:
            stream.write(raw)
        print(name, digest(raw))


if __name__ == "__main__":
    consolidate(Path(sys.argv[1]), Path(sys.argv[2]))
