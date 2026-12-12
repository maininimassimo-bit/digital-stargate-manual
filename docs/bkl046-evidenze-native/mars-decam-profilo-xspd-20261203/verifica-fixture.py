from base64 import b64decode,b64encode
import json
from pathlib import Path
import sys
import xml.etree.ElementTree as ET

sys.path.insert(0,str(Path(__file__).parent))
from verifica import FACTORY,check_baseline,check_exports,digest,implementation,pinned,source_csv
factory=pinned(r"C:/Program Files/PixInsight/library/filters.xspd",FACTORY)
csv=source_csv()
curve=implementation()
mode=sys.argv[1]
if mode=="fixture":
    fragment=curve["build"](csv)
    working=ET.fromstring(factory)
    working.append(next(ET.fromstring(fragment).iter(curve["FILTER"])))
    readback=ET.tostring(working,encoding="utf-8")
    wrong=ET.fromstring(readback)
    wrong.remove(next(element for element in wrong if element.tag==curve["FILTER"]))
    altered=ET.tostring(wrong,encoding="utf-8")
    print(json.dumps({key:b64encode(value).decode() for key,value in
                      dict(baseline=factory,fragment=fragment,readback=readback,altered=altered).items()}))
else:
    data={name:b64decode(value) for name,value in json.load(sys.stdin).items()}
    try:
        if mode=="before":
            proof=check_baseline(factory,data["before"],data["fragment"],csv,curve)
        else:
            assert mode=="after"
            proof=check_exports(factory,data["before"],data["after"],data["fragment"],csv,curve)
    except ValueError as exc:
        print(json.dumps({"error":str(exc)}))
    else:
        print(json.dumps({"proof":proof}))