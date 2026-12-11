"""Run the pinned target-coordinate check on a second July 31 exposure."""

from hashlib import sha256
import json
from pathlib import Path
import sys


def main(root, folder):
    raw=(folder/"misura.py").read_bytes()
    if sha256(raw).hexdigest()!="b966f546109df7d53033c8123d1111ae7d4f8a549335beacc74de63a43c27ca5":
        raise ValueError("Different targeted replay driver")
    source=raw.decode("utf8")
    substitutions={
        "20180508431725":"20180731245995",
        "d4782b0fc9e227c781c9de55337dcc62c6bc17bdd3ffc950584a4352e44ca339":
            "5ab07140459b4ad588efbed20365c54db1ee2c4de77d2efdd824a0158d5e102d",
        "51841ffbe255eb63a7c4ff22b6c88c3c9c064f0414ba69a03d237825d3b2d6a5":
            "0bab46271339ef05b9908f5dbd1b67ed0834c556c94d0aefc9e9e90a38457d35",
        '"/2018/0508/431725/"':'"/2018/0731/245995/"',
        '        "metadati-2019.csv"':'        "-mskimg-1100.fits":"-mskimg-full.fits",\n        "metadati-2019.csv"',
    }
    for old,new in substitutions.items():
        if source.count(old)!=1:
            raise ValueError("Previous script interface")
        source=source.replace(old,new)
    scope=dict(__name__="m20_alternate_july")
    exec(compile(source,"<pinned May sampler>","exec"),scope)
    report=scope["main"](root,folder)
    product=report["qualification"]["products"]["mskimg"]
    if product["shape"]!=[3080,3072]:
        raise ValueError("Full mask expected")
    product["url"]=product["url"].split("?")[0]
    report["schema"]="BKL046_M20_2018_ADDITIONAL_EXPOSURE_TARGET_V1"
    report["nightAlreadyRepresented"]=True
    return report


if __name__=="__main__":
    print(json.dumps(main(*(Path(arg) for arg in sys.argv[1:])),indent=2,sort_keys=True))