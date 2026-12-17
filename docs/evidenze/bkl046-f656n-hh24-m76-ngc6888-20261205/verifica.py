import argparse
from hashlib import sha256
from itertools import combinations
import json
from math import asin,cos,degrees,radians,sin,sqrt
from pathlib import Path
import sys

parser=argparse.ArgumentParser()
parser.add_argument("chip",type=int,choices=(1,2))
for name in ("root","output"):
    parser.add_argument(name,type=Path)
args=parser.parse_args()
root=args.root
here=args.output.parent
metadata=root/"BKL046-F656N-MAST-PSF-censimento-20261205/risposta.json"
pin="f1052170fe1b68905dd13cb68b6270c1ab36672203784d5a4c492ef933bbc81a"
raw=metadata.read_bytes()
assert sha256(raw).hexdigest()==pin
targets={"HH24","NGC-6888-EDGE","M-76"}
rows=sorted((r for r in json.loads(raw)["results"] if r["sci_targname"] in targets and r["sci_aec"]=="S"
             and r["sci_release_date"][:10]<="2026-12-05" and r["sci_actual_duration"]>=300
             and "SUB" not in r["sci_aper_1234"]),key=lambda r:(r["sci_start_time"],r["sci_data_set_name"]))
def angular_distance(a,b):
    x,y=map(radians,(a["sci_dec"],b["sci_dec"]))
    dra=radians(a["sci_ra"]-b["sci_ra"])
    val=sin((x-y)/2)**2+cos(x)*cos(y)*sin(dra/2)**2
    return degrees(2*asin(sqrt(min(1,val))))*3600
pairs=[(a["sci_data_set_name"],b["sci_data_set_name"]) for a,b in combinations(rows,2)
       if a["sci_targname"]==b["sci_targname"] and a["sci_start_time"][:10]!=b["sci_start_time"][:10]
       and angular_distance(a,b)<=120]
assert len(pairs)==5, pairs

def pinned(path,wanted):
    raw=path.read_bytes()
    assert sha256(raw).hexdigest()==wanted,path
    return raw.decode()

def once(text,old,new):
    assert text.count(old)==1,old
    return text.replace(old,new,1)

if args.chip==2:
    source=root/"BKL046-F656N-campi-ripetuti-guida-20261204/geometria.py"
    text=pinned(source,"7fa9eb86dd9c17712811ffcf6501b29755910fa7ad47c50b5b5daada70ca26b8")
    first,last=text.index("POINTINGS=["),text.index("PINS=")
    text=text[:first]+f"POINTINGS={pairs!r}\n"+text[last:]
    for old,new in (
        ('55d8c32727e1929f9abf96a97ee50ed5414e2e184070d5a3859311f938a4bcb8',pin),
        ('ROOT/"BKL046-SPCC-WFC3-campi-v666/F656N-response.json"',f'Path({str(metadata)!r})'),
        ('with ThreadPoolExecutor(max_workers=2) as pool:\n    groups=list(pool.map(candidate,POINTINGS))',
         'groups=[candidate(pair) for pair in POINTINGS]'),
        ('BKL046_PUBLIC_F656N_SECOND_FIELD_GEOMETRY_V1','BKL046_F656N_HH24_M76_NGC6888_UVIS2_SCREEN_V1'),
    ):
        text=once(text,old,new)
    scope={"__name__":"f656n_geometry","__file__":str(here/"verifica.py")}
else:
    source=root/"BKL046-F656N-coppie-inedite-censimento-20261204/chip1.py"
    text=pinned(source,"67ff78b2fe8dbe7040df423082e2922c2aac320b4d5da31d7bf0da858ba616ce")
    input_path=here/"UVIS2-a.json"
    input_raw=input_path.read_bytes()
    catalog=json.loads(input_raw)
    assert [tuple(g["datasets"]) for g in catalog["pointings"]]==pairs
    for old,new in (
        ('1ecaabaa27dbee7c16ad6e91ea25a7c28db3fae2c01857027355b65da7c95ffd',sha256(input_raw).hexdigest()),
        ('HERE/"misura.json"','HERE/"UVIS2-a.json"'),
        ('    if len(keys)!=21 or sum(map(len,pairs.values()))!=29:', '    if not keys or not sum(map(len,pairs.values())):'),
        ('BKL046_F656N_CHIP_ONE_FEASIBILITY_V1','BKL046_F656N_HH24_M76_NGC6888_UVIS1_SCREEN_V1'),
    ):
        text=once(text,old,new)
    scope={"__name__":"__main__","__file__":str(here/"verifica.py")}
sys.argv=[str(source),str(args.output)]
exec(compile(text,str(source),"exec"),scope)