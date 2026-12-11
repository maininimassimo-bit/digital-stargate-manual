"""Replay the frozen Orion pair fitter over the corners of the archived cuts."""
from hashlib import sha256
import json
from pathlib import Path
import sys
import tempfile


ROOT = Path(__file__).parent
ORIGINAL = Path("O:/BKL046-ZTF-Orione-Coppie-PS1-Catalogo-Ampio-20261209")
BASE_ENGINE = "cd2573f98655c0d63ad71f0b0b86ec9957f0d613906b3fc97a4f1d00fff91534"
BASE_PLAN = "40148430c447c5050769222886ec53bd323317d80508bd98e0ac397b9de33d46"
BASE_RESULT = "4374eed7bfad0626c03fe97476e725a8d8024fd8b33410c484d439082eda9d49"
PLAN = "c110244032d85516530986e11fc1799848bb72babe8e82423448761ecede4630"
ACQUISITION = "b2c545ac7d33c87d300fa24d3204cdd1a821c4af11bda126e87953e97e776dd0"


def pinned(path, digest):
    raw = path.read_bytes()
    if sha256(raw).hexdigest()!=digest:
        raise ValueError(f"Pin differs: {path.name}")
    return raw


def once(source, old, new):
    if source.count(old)!=1:
        raise ValueError("Frozen instrumentation boundary differs")
    return source.replace(old,new)


def main(args):
    orion, previous, pair, isolated, calibration, output = args
    expansion = json.loads(pinned(ROOT/"protocollo.json",PLAN))
    base = json.loads(pinned(ORIGINAL/"protocollo.json",BASE_PLAN))
    original = json.loads(pinned(ORIGINAL/"riscontro.json",BASE_RESULT))
    receipt = json.loads(pinned(ROOT/"acquisizione.json",ACQUISITION))
    if (original["completePairs"]!=10 or original["fullTransferSupport"] or
            receipt["exactPriorRows"]!=6509 or receipt["rows"]!=receipt["countResponse"]["data"][0][0]):
        raise ValueError("Unexpected cone or pair baseline")
    plan = dict(base,**expansion)
    source = pinned(ORIGINAL/"misura.py",BASE_ENGINE).decode()
    source = once(source,BASE_PLAN,PLAN)
    source = once(source,"9a4b06578ed044578ff45fa161a21a7dac265e71060ebe1b2f278bab927dd469",ACQUISITION)
    source = once(source,'\n    plan = json.loads(pinned(root / "protocollo.json", authority))\n','\n    plan = expanded_plan\n')
    source = once(source,'    catalog = root / "ps1-ampio.csv"','    catalog = root / "ps1-quadrante.csv"')
    scope = dict(__file__=str(ROOT/"misura.py"),__name__="orion_corner_driver",expanded_plan=plan)
    exec(compile(source,str(ORIGINAL/"misura.py"),"exec"),scope)
    with tempfile.TemporaryDirectory(prefix="bkl046-orion-corners-") as directory:
        record = Path(directory)/"fit.json"
        scope["main"](orion,previous,pair,isolated,calibration,record)
        value = json.loads(record.read_bytes())
    original_ids = set(original["completePairIds"])
    expanded_ids = set(value["completePairIds"])
    if not original_ids <= expanded_ids or value["visited"]!=original["visited"] or not value["calibrationControlsDisjoint"]:
        raise ValueError("Prior pair cohort or exposure visits changed")
    result = dict(value,originalWideCatalogRows=receipt["priorRows"],verifiedWideCatalogOverlap=receipt["exactPriorRows"],
                  priorCompletePairs=len(original_ids),newCompletePairs=len(expanded_ids-original_ids),
                  previousExpandedReceiptSha256=BASE_RESULT,cornerRadiusArcsec=expansion["candidateRadiusArcsec"],
                  crossFieldValidated=False)
    with output.open("x",encoding="utf-8",newline="\n") as writer:
        json.dump(result,writer,sort_keys=True,indent=2,allow_nan=False)
        writer.write("\n")


if __name__ == "__main__":
    main(tuple(Path(arg) for arg in sys.argv[1:]))
