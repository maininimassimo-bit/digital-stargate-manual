"""Reconcile measured dark covariance, synthetic CFA error and real color evidence."""
from hashlib import sha256
import gzip
import json
from pathlib import Path
import sys

INDEX = "9881dc3907387b2046713b07d80f13cd2028dc04d0c5709178e1eb0b32806382"
NOISE = ("calibratorNoise", "cfaPropagation", "cfaApertureMse")
COLOR = ("empiricalColorCovariance", "instrumentalRepeatability", "heldoutSpectralColor")
LINKS = {
    "CFA_DITHER_DRIZZLE/4": ("cfaPropagation", "cfaApertureMse", "instrumentalRepeatability", "heldoutSpectralColor"),
    "NOISE_FLUX/1": NOISE,
    "NOISE_FLUX/3": (*NOISE, "empiricalColorCovariance"),
    "FILTER_COLOR/1": ("heldoutSpectralColor",),
    "FILTER_COLOR/4": COLOR,
    "OWNER_FINAL_CONSOLIDATED_KNOWLEDGE_FILE_04": (*NOISE, *COLOR),
    "OWNER_FINAL_CONSOLIDATED_KNOWLEDGE_FILE_05": (*NOISE, *COLOR),
    "OWNER_FINAL_COMPLETE_GITHUB_TRANSFER_03": (*NOISE, *COLOR),
}

def demand(valid,error):
    if not valid:
        raise ValueError(error)

def read(path,pin):
    raw = path.read_bytes()
    demand(sha256(raw).hexdigest()==pin,f"Changed bytes: {path.name}")
    return raw

def encode(value):
    return (json.dumps(value,sort_keys=True,indent=2,allow_nan=False,ensure_ascii=False)+"\n").encode()

def main(index,inputs,out):
    sources = json.loads(read(index,INDEX).decode("utf-8-sig"))
    raw = {name:read(inputs/row["leaf"],row["sha256"]) for name,row in sources.items()}
    raw["calibration"] = gzip.decompress(raw["calibration"])
    data = {n:json.loads(v) for n,v in raw.items() if not n.endswith("Method")}
    ledger,parent = data["ledger"],data["knowledge"]
    demand(ledger["schema"]=="BKL046_RESIDUAL_LEDGER_V291" and
           parent["schema"]=="BKL046_KNOWLEDGE_ADDENDUM_V291" and
           ledger["knowledgeSha256"]==sources["knowledge"]["sha256"],"Prior knowledge binding differs")
    demand(ledger["coverage"]==dict(criteria=14521,ownerCriteriaOpen=19,requirements=4920,
           scientificAxesOpen=25,scientificClosures=0,scientificFamiliesOpen=7) and
           len(ledger["axes"])==25 and all(row["open"] for row in ledger["axes"]) and
           len({row["id"].partition("/")[0] for row in ledger["axes"]})==7 and
           len(ledger["ownerCriteria"])==19 and
           all(row["status"]=="NOT_YET_SATISFIED" for row in ledger["ownerCriteria"]) and
           not ledger["completeGithubTransferVerified"] and not ledger["finalKnowledgeAccepted"] and
           parent["scientificClosures"]==0 and not parent["finalKnowledgeAccepted"],"Open scope differs")
    cal, prop, mse, cross, real, xp, sensitivity = (
        data[n] for n in ("calibration","propagation","mse","cross","real","xp","xpSensitivity"))
    demand(all(v["nativeExecutions"]==v["scientificClosures"]==0 for v in (cal,prop,mse,cross,real,xp,sensitivity)),
           "Native status promoted")
    demand(prop["pins"]["calibratorReport"]==sha256(raw["calibration"]).hexdigest()==cross["pins"]["calibratorReport"]
           and mse["pins"]["dark"]==sources["propagation"]["sha256"]
           and mse["pins"]["bias"]==cross["pins"]["biasReport"]
           and cross["pins"]["empiricalDriver"]==sources["propagationMethod"]["sha256"],"Synthetic lineage differs")
    demand(sensitivity["pins"]["prior"]==sources["xp"]["sha256"] and
           sensitivity["pins"]["driver"]==sources["xpMethod"]["sha256"] and
           sensitivity["pins"]["gaiaJoin"]==xp["pins"]["gaiaJoin"] and
           sensitivity["pins"]["gaiaPassband"]==xp["pins"]["gaiaPassband"],"Spectral lineage differs")
    demand(cal["maskTrainingExcludesComparedExposurePair"] and not prop["observedCfaScienceGeometry"] and
           not mse["gainMeasured"] and not cross["magnitudeColors"] and
           real["commonSupportAcrossBothChannelsRoutesAndHalves"] and
           not real["absoluteColorCalibrated"] and not xp["absoluteThroughputMeasured"] and
           not xp["offsetEstimatedOnHeldoutStars"],"Model scope differs")
    groups = {f:{g:v for g,v in cal[f].items()} for f in ("m8m20","ic1805")}
    demand([len(groups[f][g]["pairs"]) for f,g in (("m8m20","dark"),("m8m20","shortDark"),
           ("ic1805","biases"),("ic1805","darks"))]==[7,7,5,8],"Exposure roster differs")
    demand(sum(len(g["points"]) for g in prop["groups"].values())==
           sum(len(g["points"]) for g in cross["groups"].values())==42,"Geometry roster differs")
    counts = {}
    for channel in "RGB":
        counts[channel] = {scale:sum(r[channel][gain]["scaleResults"][scale]["fullStrictBetter"]
                for group in mse["summary"].values() for r in group.values() for gain in r[channel])
            for scale in ("4.0","64.0","256.0")}
        demand(counts[channel]["4.0"]==504 and counts[channel]["256.0"]==0,"MSE ordering differs")
    color_counts = {}
    for color in ("R-G","B-G"):
        rows = [gain for group in cross["groups"].values() for model in group["summary"][color].values()
                for gain in model["gainScenarios"].values()]
        color_counts[color] = dict(strictAt64=sum(v["64.0"]["strictBetterFull"] for v in rows),
                                   preferenceChanges=sum(s["crossColorChangesPreference"] for v in rows for s in v.values()))
    demand(color_counts=={"R-G":{"strictAt64":502,"preferenceChanges":0},
                          "B-G":{"strictAt64":504,"preferenceChanges":2}},"Cross-color ordering differs")
    demand({f:(g["fitUsed"],g["heldoutUsed"]) for f,g in xp["fields"].items()}==
           {"IC1805":(12,8),"M8M20":(16,16)},"Gaia XP populations differ")
    for result in sensitivity["fields"]["M8M20"]["models"].values():
        for case in result.values():
            positive = [row["region"] for row in case["outcomes"]["omitSectorFromBoth"]
                        if row["scores"]["sharedCfaOffset"]["debayerMinusDirect"]>0]
            demand(positive==["14"],"Influential region differs")

    findings = {
        "calibratorNoise":dict(sources=[sources["calibration"]],mosaicApertures={
            field:{group:item["summary"]["mosaicParityCentered"] for group,item in records.items()}
            for field,records in groups.items()},physicalOriginIdentified=False),
        "cfaPropagation":dict(sources=[sources["propagation"]],byRegion={
            name:row["summary"] for name,row in prop["groups"].items()},geometryIsSyntheticBayer=True),
        "cfaApertureMse":dict(sources=[sources["mse"]],strictBetterCountByChannelAndScale=counts,
                              modelCasesPerChannelAndScale=504,measuredGain=False),
        "empiricalColorCovariance":dict(sources=[sources["cross"]],computedColorCounts=color_counts,
                                       magnitudeColors=False,modelCasesPerColorAndScale=504),
        "instrumentalRepeatability":dict(sources=[sources["real"]],byField={
            f:row["summary"] for f,row in real["fields"].items()},absoluteColorCalibrated=False),
        "heldoutSpectralColor":dict(sources=[sources[k] for k in ("xp","xpSensitivity")],byField=xp["fields"],
                                   influentialExcludedM8M20Sector="14",detectorThroughputMeasured=False),
    }
    linked = set()
    for row in (*ledger["axes"],*ledger["ownerCriteria"]):
        criterion = row["id"]
        if criterion in LINKS:
            linked.add(criterion)
            row["additionalEvidenceV292"] = dict(references=LINKS[criterion],statusChanged=False)
    demand(linked==set(LINKS),"Unresolved criteria links")
    knowledge = encode(dict(schema="BKL046_KNOWLEDGE_ADDENDUM_V292",baseVersion=parent["baseVersion"],
                            delivery=parent["delivery"],parentSha256=sources["knowledge"]["sha256"],
                            additions=findings,finalKnowledgeAccepted=False,scientificClosures=0))
    ledger.update(schema="BKL046_RESIDUAL_LEDGER_V292",previousLedgerSha256=sources["ledger"]["sha256"],
                  knowledgeSha256=sha256(knowledge).hexdigest(),scientificClosuresAdded=0,
                  reconciliationV292=dict(sources=sources,criteriaSupplemented=sorted(linked)))
    out.mkdir()
    for name,payload in (("conoscenza-v292.json",knowledge),("rendiconto-v292.json",encode(ledger))):
        with (out/name).open("xb") as writer:
            writer.write(payload)
        print(name,sha256(payload).hexdigest())

if __name__=="__main__":
    main(*(Path(x) for x in sys.argv[1:]))
