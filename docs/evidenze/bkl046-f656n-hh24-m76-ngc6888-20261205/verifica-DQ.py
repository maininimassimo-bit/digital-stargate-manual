import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

parser=argparse.ArgumentParser()
for name in ("root","output"):
    parser.add_argument(name,type=Path)
args=parser.parse_args()
folder=args.output.parent
source=args.root/"BKL046-F656N-coppie-inedite-censimento-20261204/verifica-DQ-S308.py"
pin="45d57d9419755bfc3f85d883782ea86994c70f299b0475a81217c3c3bc8558f1"
raw=source.read_bytes()
assert sha256(raw).hexdigest()==pin
text=raw.decode()
plan=folder/"protocollo-NGC6888.json"
ingress=folder/"ingressi-NGC6888.json"
plan_pin=sha256(plan.read_bytes()).hexdigest()
ingress_pin=sha256(ingress.read_bytes()).hexdigest()
geometry1="5656f5e6a260f92c0a05799dce2e9bfa62a2749c5881a797d78f35672d9dff73"
geometry2="09865c85b86b62e134f869702976ee88622ba37de53cd24b739a12fa270d368e"
protocol=json.loads(plan.read_bytes())
assert protocol["sourceGeometryUVIS1Sha256"]==geometry1
assert protocol["sourceGeometryUVIS2Sha256"]==geometry2 and protocol["dqMustEqual"]==0
assert sha256((folder/"UVIS1-a.json").read_bytes()).hexdigest()==geometry1
assert sha256((folder/"UVIS2-a.json").read_bytes()).hexdigest()==geometry2
for before,after in (
    ("1ecaabaa27dbee7c16ad6e91ea25a7c28db3fae2c01857027355b65da7c95ffd",geometry2),
    ("c093315b965d67ac4d73b0f9d1edb4aa7c165bbea16b3772d497403e389f6d4b",plan_pin),
    ("97a0584af3db6ac40d7c47e05fb5290719a3bcad04d90b0c16a9b2fd4b8b3991",ingress_pin),
    ('"protocollo-S308-DQ.json"','"protocollo-NGC6888.json"'),
    ('"ingressi-S308.json"','"ingressi-NGC6888.json"'),
    ('if tuple(x["root"] for x in inputs["files"])!=tuple(signed_plan["pair"]):',
     'if inputs["selectionSha256"]!=PLAN or tuple(x["root"] for x in inputs["files"])!=tuple(signed_plan["sourceRoots"]):'),
    ('"misura.json"','"UVIS2-a.json"'),
    ('"IC2B010C0","IC2B020A0"','"IFIV01040","IFIV02020"'),
    ('signed_plan["supportRadiiPixel"]','signed_plan["radiiPx"]'),
    ('HERE/"ic2b010c0-gaia.json",group["gaiaSha256"]','HERE/"ifiv01040-gaia.json",signed_plan["gaiaSha256"]'),
    ('HERE/spec["file"]','HERE/(spec["root"]+"-flc.fits")'),
    ('    a,b=signed_plan["pair"]','    a,b=signed_plan["sourceRoots"]'),
    ('BKL046_F656N_S308_PHYSICAL_DQ_SUPPORT_V1','BKL046_F656N_NGC6888_FULL_DQ_SUPPORT_V1'),
    ('signed_plan["requiredPerGroup"]','signed_plan["requiredSupportPerGroup"]'),
    ('            for version in (1,2):',
     '            event=signed_plan["sourceRoots"].index(root)\n'
     '            h=hd[0].header\n'
     '            if (h["ROOTNAME"].lower()!=root or int(h["PROPOSID"])!=signed_plan["program"]\n'
     '                or h["FILTER"]!="F656N" or h["DATE-OBS"]!=signed_plan["utcDates"][event]\n'
     '                or h["EXPTIME"]!=signed_plan["exposureSeconds"][event]):\n'
     '                raise ValueError("Unexpected FLC provenance")\n'
     '            for version in (1,2):'),
):
    assert text.count(before)==1,before
    text=text.replace(before,after,1)
sys.argv=[str(source),str(args.output)]
exec(compile(text,str(source),"exec"),{"__file__":str(folder/"verifica-DQ.py"),"__name__":"__main__"})