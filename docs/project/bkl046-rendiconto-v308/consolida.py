"""Reconcile real Bayer registration and photometric sensitivity to the BKL-046 ledger."""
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
    require(parent["schema"] == "BKL046_KNOWLEDGE_ADDENDUM_V307"
            and ledger["schema"] == "BKL046_RESIDUAL_LEDGER_V307"
            and ledger["knowledgeSha256"] == sources["knowledge"][2]
            and ledger["coverage"] == coverage and len(axes) == len(ledger["axes"]) == 25
            and len({key.split("/")[0] for key in axes}) == 7
            and all(row["open"] for row in axes.values())
            and len(owners) == len(ledger["ownerCriteria"]) == 19
            and all(row["status"] == "NOT_YET_SATISFIED" for row in owners.values())
            and not ledger["completeGithubTransferVerified"] and not ledger["finalKnowledgeAccepted"],
            "PARENT_SCOPE")
    ic, ic_omit, m8, m8_omit = (documents[k] for k in ("ic1805", "icOmissions", "m8m20", "m8Omissions"))
    require(all(report["nativeExecutions"] == report["scientificClosures"] == 0
                for report in (ic, ic_omit, m8, m8_omit)) and ic["baselineExactReplay"]
            and m8["baselineReproduced"] and ic_omit["sourceP90Reproduced"]
            and ic_omit["sourceSha256"] == sources["ic1805"][2]
            and m8_omit["replayedInputP90"], "PHOTOMETRY_SCOPE")
    require(ic["eligibleSourceAssociations"] == 319 and ic["retainedAssociations"] == 206
            and sum(sum(r["posesByHalf"]) for r in ic["rows"]) == 206
            and len(ic["rows"]) == 32 and len(m8["rows"]) == 53 and m8["frames"] == 14, "FRAME_SCOPE")
    def stars(report, channel, ordinal):
        return {r[ordinal] for r in report["rows"] if all(
            r["results"][cal][channel]["state"] == "MEASURED" for cal in "AB")}

    def support(report, omitted, ordinal, expected, rgb):
        by_color = {c: stars(report, c, ordinal) for c in ("R", "G", "B")}
        require([len(v) for v in by_color.values()] == expected
                and len(set.intersection(*by_color.values())) == rgb == omitted["commonRgbStars"]
                and [r["stars"] for r in omitted["results"]["perChannel"]] == expected, "SAME_STAR_SUPPORT")
        return by_color

    support(ic, ic_omit, "ordinal", [8, 11, 8], 8)
    m8_stars = support(m8, m8_omit, "star", [38, 53, 38], 38)
    ic_joint = ic_omit["commonGreenBlue"]
    require([(r["observations"], r["greenCfaAndBlueDebayer"]) for r in ic_joint.values()]
            == [(1, 1), (8, 8), (28, 22)], "IC1805_OMISSION_COUNTS")
    r, g, b = m8_omit["results"]["perChannel"]
    g_common, = (r for r in m8_omit["results"]["commonRgb"] if r["channel"] == "G")
    require([r["channel"], g["channel"], b["channel"]] == ["R", "G", "B"], "CHANNEL_ORDER")
    require([(b["omissions"][k]["joint"]["observations"],
              b["omissions"][k]["joint"]["bothCalibrationsSwitchWithCenter"])
             for k in ("0", "1", "2")] == [(1, 1), (38, 36), (703, 627)], "BLUE_CENTER_SWITCH")
    require(g["omissions"]["2"]["joint"]["allCfa"] == 1378
            and g_common["omissions"]["2"]["joint"]["allDebayer"] == 563
            and r["omissions"]["2"]["joint"]["allCfa"] == 671, "M8_OMISSION_COUNTS")
    # Independently reproduce the P90 signs for both green populations.
    def p90(values):
        data = sorted(values)
        i, r = divmod(9 * (len(data)-1), 10)
        return data[i] if r == 0 else data[i] + r/10 * (data[i+1]-data[i])

    green = {}
    for bank, membership in (("perChannel", m8_stars["G"]), ("commonRgb", set.intersection(*m8_stars.values()))):
        data = [r for r in m8["rows"] if r["star"] in membership]
        stored, = (r for r in m8_omit["results"][bank] if r["channel"] == "G")
        green[bank] = []
        for detail in stored["omissions"]["0"]["details"]:
            cal, geometry = detail["calibration"], detail["geometry"]
            levels = []
            for method in ("directCfa", "debayerFirst"):
                fluxes = [r["results"][cal]["G"]["flux"][geometry][method] for r in data]
                levels.append(p90(200*abs(a-b)/(a+b) for a, b in fluxes))
            delta = levels[1] - levels[0]
            require(abs(delta - detail["minimumPp"]) < 1e-12
                    and (delta > 0) == (bank == "perChannel"), "GREEN_SUPPORT_SWITCH")
            green[bank].append(dict(calibration=cal, geometry=geometry, deltaPp=delta))
    dependencies = parent["dependencies"]
    limits = [
        "The archival calibration is provisional; half-stack repeatability is not absolute flux calibration.",
        "The green result conditions on channel-specific availability or on common RGB stars.",
        "The blue center result uses the same archived affine map in the compared binned conditions.",
        "Overlapping omissions are descriptive; native PixInsight transfer on independent acquisitions is still required.",
    ]
    knowledge = encode(dict(
        schema="BKL046_KNOWLEDGE_ADDENDUM_V308", baseVersion=parent["baseVersion"],
        parentSha256=sources["knowledge"][2], delivery=parent["delivery"],
        finalKnowledgeAccepted=False, scientificClosures=0, dependencies=dependencies,
        additions=dict(bayerRegistration=dict(
            ic1805=dict(commonRgbStars=8, retainedAssociations=206, jointGreenBlue=ic_joint),
            m8m20=dict(commonRgbStars=38, blueCenterSwitch={k:v["joint"] for k,v in b["omissions"].items()},
                       greenSupportDeltaPp=green, greenAllCfaPairedOmissions=1378,
                       greenRgbAllDebayerPairedOmissions=563)), limits=limits)))
    links = {"CFA_DITHER_DRIZZLE/3": ["ic1805", "m8m20", "m8Omissions"],
             "CFA_DITHER_DRIZZLE/4": ["ic1805", "icOmissions", "m8m20", "m8Omissions"],
             "FILTER_COLOR/4": ["icOmissions", "m8Omissions"]}
    for key, references in links.items():
        axis = axes[key]
        require("additionalEvidenceV308" not in axis, "IMMUTABLE_LINK")
        axis["additionalEvidenceV308"] = dict(references=references, statusChanged=False)
    keys = ("schema", "previousLedgerSha256", "knowledgeSha256", "scientificClosuresAdded")
    ledger.update(schema="BKL046_RESIDUAL_LEDGER_V308", previousLedgerSha256=sources["ledger"][2],
                  knowledgeSha256=digest(knowledge), scientificClosuresAdded=0,
                  reconciliationV308=dict(sources=sources, criteriaSupplemented=sorted(links),
                                          dependencies=dependencies))
    reverse = deepcopy(ledger)
    for row in reverse["axes"]:
        if row["id"] in links:
            del row["additionalEvidenceV308"]
    del reverse["reconciliationV308"]
    for key in keys:
        reverse[key] = previous[key]
    require(reverse == previous, "UNSCOPED_CHANGE")
    destination.mkdir()
    for name, value in (("conoscenza-v308.json", knowledge),
                        ("rendiconto-v308.json", encode(ledger))):
        with (destination / name).open("xb") as stream:
            stream.write(value)
        print(name, digest(value))


if __name__ == "__main__":
    consolidate(Path(sys.argv[1]), Path(sys.argv[2]))
