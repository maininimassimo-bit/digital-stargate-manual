"""Run the frozen expanded-width profile test on a reserve Gaia source."""
from hashlib import sha256
import json
from pathlib import Path
import sys

PIN="157f0605b20098080d00e6cab4464e3f96b9d0d725f64887b1aca1c204f56ba2"
SELECTION="17e48415e9934550f0808081a85357023b39e5bf32e38e4357bcf6992aac3203"
CORE_OLDER_CODE="c25e8da67f971cb7b6d097524d206dbf9a279383f88f6e0a33c30c4a21b28152"
PREVIOUS_EXPANDED="b5cd5b204fa672b89f5b7b3156d2c55d88f351f226d8de8c9edb68a880fdb186"
NEW_FITS={"4066021246799840128":"071d02b023a3dc15b6c6aa6f7fc9adc71cf9560c1ad98c3d6e1f0e6c98acc3cf"}


def read(path, expected):
    data=path.read_bytes()
    if sha256(data).hexdigest()!=expected:
        raise ValueError(f"SOURCE_PIN: {path}")
    return data


def main(runtime,parent,original,earlier_report,cubes,output):
    home=Path(__file__).parent
    reserve=json.loads(read(home/"protocollo.json",PIN))
    selected=json.loads(read(home/"selezione.json",SELECTION))
    previous=json.loads(read(earlier_report,PREVIOUS_EXPANDED))
    reference=json.loads(read(original/"protocollo.json",reserve["parentPolicySha256"]))
    assert previous["fixedEastNorthArcsec"]==selected["fixedEastNorthArcsec"]
    assert previous["expandedSigmaGridArcsec"]==reserve["referenceSigmaGridArcsec"]
    assert not {row["sourceId"] for row in previous["rows"]}.intersection(NEW_FITS)
    assert previous["acceptedShiftedCores"]==2
    code=read(original/"misura.py",CORE_OLDER_CODE).decode()
    for old,new in [
        ("from seleziona import PIN,read","PIN=reserve_pin"),
        ('    policy=json.loads(read(home/"protocollo.json",PIN))','    policy=reference_policy'),
        ('    frozen=json.loads(read(home/"selezione.json",SELECTION))','    frozen=reserve_selection'),
        ('    assert {row["sourceId"] for row in frozen["chosen"]}==FILES.keys()',
         '    FILES=reserve_fits\n    assert {row["sourceId"] for row in frozen["chosen"]}==FILES.keys()'),
        ('    cfg["centroidGridArcsec"]=[round(i*step,3) for i in range(-radius,radius+1)]',
         '    cfg["centroidGridArcsec"]=[round(i*step,3) for i in range(-radius,radius+1)]\n'
         '    cfg["sigmaGridArcsec"]=expanded_grid'),
    ]:
        assert code.count(old)==1,old
        code=code.replace(old,new)
    scope=dict(__file__=str(original/"misura.py"),__name__="m8_reserve",read=read,reserve_pin=PIN,
               reserve_selection=selected,reserve_fits=NEW_FITS,reference_policy=reference,
               expanded_grid=reserve["referenceSigmaGridArcsec"])
    exec(compile(code,scope["__file__"],"exec"),scope)
    draft=output.with_suffix(".raw.json")
    scope["main"](runtime,parent,cubes,draft)
    newest=json.loads(draft.read_bytes())
    tested=[*previous["rows"],*newest["rows"]]
    ctrl=[c for r in tested for c in r["controls"] if c["status"]=="EVALUATED"]
    accepted=sum(row["shiftedPass"] for row in tested)
    passes=sum(c["passes"] for c in ctrl)
    qualifies=(accepted>=reference["minimumAcceptedHeldCores"]
               and len(ctrl)>=reference["minimumEvaluatedControlOffsets"] and passes==0)
    result=dict(schema="BKL046_M8_MUSE_AUG24_RESERVE_CORE_RESULT_V1",protocolSha256=PIN,selectionSha256=SELECTION,
                fixedEastNorthArcsec=selected["fixedEastNorthArcsec"],newRows=newest["rows"],earlierAcceptedCores=2,
                treatedSources=len(tested),combinedAcceptedCores=accepted,combinedEvaluatedControls=len(ctrl),
                combinedPassingControls=passes,limitedPointingCriterionMet=qualifies,
                relativeDiffusePsfVerified=False,nativeExecutions=0,scientificClosures=0)
    with output.open("x",encoding="utf-8",newline="\n") as f:
        json.dump(result,f,indent=2,sort_keys=True,allow_nan=False)
        f.write("\n")


if __name__=="__main__":
    main(*(Path(value) for value in sys.argv[1:]))