from hashlib import sha256
import json
from pathlib import Path
import re
import sys


def main():
    directory=Path(sys.argv[1])
    detector_bytes=(directory/"riscontro.json").read_bytes()
    context_bytes=(directory/"riscontro-contesto.json").read_bytes()
    detector=json.loads(detector_bytes)
    context=json.loads(context_bytes)
    if detector["pilotOnly"] or detector["pairs"]!=54 or len(context["rows"])!=24:
        raise ValueError("Incomplete context or DQ analysis")
    if len(detector["measures"])!=54:
        raise ValueError("Exposure/source pairs missing")
    measurements={(row["file"],row["sourceId"]):row for row in detector["measures"]}
    if len(measurements)!=54:
        raise ValueError("Duplicated DQ exposures")
    slots=[]
    for row in context["rows"]:
        contributions=[]
        for item in row["contributingInputs"]:
            match=re.fullmatch(r"([a-z0-9]+_flc\.fits)\[sci,([12])\]",item["inputImage"])
            if not match:
                raise ValueError(f"Unknown input syntax {item['inputImage']}")
            name,chip=match.group(1),int(match.group(2))
            detector_row=measurements[name,row["sourceId"]]
            scan=detector_row["scans"].get("Gaia")
            good_chip=scan is not None and scan["chip"]==chip
            contributions.append(dict(
                file=name,drizzleChip=chip,central=item["central"],neighborhoodPixels=item["neighborhoodPixels"],
                detectorChipMatches=good_chip,gaiaPeakConfirmed=good_chip and scan["brightPeakAtPredictedCenter"],
                fullWell256Core=scan["fullWell256Core"] if good_chip else None,
                fullWell256Radius7=scan["fullWell256Radius7"] if good_chip else None,
                adc2048Core=scan["adc2048Core"] if good_chip else None,
                adc2048Radius7=scan["adc2048Radius7"] if good_chip else None,
                coreOtherFlags=scan["coreOtherFlags"] if good_chip else None,
                recalibratedVersion=detector_row["calibrationVersion"],
            ))
        central=[item for item in contributions if item["central"]]
        verified=[item for item in central if item["gaiaPeakConfirmed"]]
        slots.append(dict(
            sourceId=row["sourceId"],mosaic=row["mosaic"],originalVersions=row["calibrationVersions"],
            centralExposureSeconds=row["centralExposureSeconds"],contributions=contributions,
            centralContributors=len(central),centralPeaksConfirmed=len(verified),
            containsAnyObservedSaturationCore=any(item["fullWell256Core"] or item["adc2048Core"] for item in contributions),
            containsAnyObservedSaturationRadius7=any(item["fullWell256Radius7"] or item["adc2048Radius7"] for item in contributions),
        ))
    result=dict(schema="BKL046_N11B_ACS_PSF_SATURATION_CONTEXT_JOIN_V1",
                detectorSha256=sha256(detector_bytes).hexdigest(),
                contextSha256=sha256(context_bytes).hexdigest(),
                slotsWithCentralContributions=sum(row["centralContributors"]>0 for row in slots),
                slotsWithConfirmedPeak=sum(row["centralPeaksConfirmed"]>0 for row in slots),
                noCentralContributorsConfirmed=sum(row["centralPeaksConfirmed"]==0 for row in slots),
                slotsWithCoreSaturation=sum(row["containsAnyObservedSaturationCore"] for row in slots),
                slotsWithNearbySaturation=sum(row["containsAnyObservedSaturationRadius7"] for row in slots),
                slots=slots,empiricalPsfQualified=False,nativeExecutions=0)
    with (directory/"sintesi.json").open("x",encoding="utf-8",newline="\n") as out:
        json.dump(result,out,indent=2,allow_nan=False)
        out.write("\n")


if __name__=="__main__":
    main()