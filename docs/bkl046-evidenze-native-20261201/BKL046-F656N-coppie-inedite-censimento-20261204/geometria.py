from collections import defaultdict
from hashlib import sha256
from itertools import combinations
import json
from math import asin,cos,degrees,radians,sin,sqrt
from pathlib import Path
import sys

ROOT=Path("U:/coordinatore-r4-bkl046")
HERE=Path(__file__).parent
META=ROOT/"BKL046-F656N-censimento-pose-dirette-20261204/risposta.json"
ORIGINAL=ROOT/"BKL046-F656N-campi-ripetuti-guida-20261204/geometria.py"
CODE="7fa9eb86dd9c17712811ffcf6501b29755910fa7ad47c50b5b5daada70ca26b8"
PUBLIC_META="f1052170fe1b68905dd13cb68b6270c1ab36672203784d5a4c492ef933bbc81a"
PAIRS=[
    ("IBOG01010","IBOG10010"),
    ("IBOG01010","IC7P09010"),
    ("IC2B010C0","IC2B020A0"),
    ("ICDH01030","IFAG01030"),
    ("IBCX04G4Q","IFAGC1030"),
    ("ICVN10030","ICVN09030"),
    ("IBBZ01WLQ","IFI403N5Q"),
    ("IC9K06020","IE8701C5Q"),
    ("IE6I01011","IE6I02011"),
    ("IEC34A050","IEC34B050"),
    ("IENTA1010","IENTZ2010"),
    ("IENTB1010","IENTZB010"),
]
DAY="2026-12-04"


def checked(path,pin):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=pin:
        raise ValueError(f"Pin differs: {path.name}")
    return raw


def separation(a,b):
    f,g=map(radians,(a["sci_dec"],b["sci_dec"]))
    dra=radians(a["sci_ra"]-b["sci_ra"])
    h=sin((f-g)/2)**2+cos(f)*cos(g)*sin(dra/2)**2
    return degrees(2*asin(sqrt(min(1,h))))*3600


def main():
    rows=json.loads(checked(META,PUBLIC_META))["results"]
    selected=sorted((r for r in rows if r["sci_aec"]=="S" and
                     r["sci_release_date"][:10]<=DAY and r["sci_actual_duration"]>=300 and
                     r["scp_scan_type"] in ("","N","NONE",None)),key=lambda a:(a["sci_start_time"],a["sci_data_set_name"]))
    pairs=defaultdict(list)
    available={}
    for a,b in combinations(selected,2):
        if a["sci_start_time"][:10]==b["sci_start_time"][:10]:
            continue
        distance=separation(a,b)
        if distance>120:
            continue
        key=tuple(sorted({a["sci_targname"],b["sci_targname"]}))
        a_id,b_id=a["sci_data_set_name"],b["sci_data_set_name"]
        record=dict(datasets=[a_id,b_id],distanceArcsec=distance,apertures=[a["sci_aper_1234"],b["sci_aper_1234"]],
                    programIds=[a["sci_pep_id"],b["sci_pep_id"]])
        pairs[key].append(record)
        available[a_id,b_id]=(key,record)
    if len(available)!=5412 or len(pairs)!=38:
        raise ValueError("Frozen search inventory differs")
    for a,b in PAIRS:
        if (a,b) not in available:
            raise ValueError(f"Pair {a} {b} outside immutable scan")
    census_path=Path(sys.argv[1]).with_name(Path(sys.argv[1]).stem+"-inventario.json")
    with census_path.open("x",encoding="utf-8",newline="\n") as f:
        json.dump(dict(schema="BKL046_WFC3_F656N_CROSS_DATES_INVENTORY_V1",metadataSha256=PUBLIC_META,
                       totalPublicDatedScienceOver300s=len(selected),pairsWithin120Arcsec=len(available),
                       targetGroups=len(pairs),screenedPairs=[
                           dict(targets=list(available[pair][0]),**available[pair][1]) for pair in PAIRS]),
                  f,indent=2,allow_nan=False)
        f.write("\n")
    code=checked(ORIGINAL,CODE).decode()
    start=code.index("POINTINGS=[")
    end=code.index("PINS=",start)
    code=code[:start]+f"POINTINGS={PAIRS!r}\n"+code[end:]
    replacements={
        "55d8c32727e1929f9abf96a97ee50ed5414e2e184070d5a3859311f938a4bcb8":PUBLIC_META,
        'ROOT/"BKL046-SPCC-WFC3-campi-v666/F656N-response.json"':"Path("+repr(str(META))+")",
        "BKL046_PUBLIC_F656N_SECOND_FIELD_GEOMETRY_V1":"BKL046_PUBLIC_F656N_CROSS_DATE_SCREEN_V1",
        "with ThreadPoolExecutor(max_workers=2) as pool:\n    groups=list(pool.map(candidate,POINTINGS))":"groups=[candidate(pair) for pair in POINTINGS]",
    }
    for old,new in replacements.items():
        if code.count(old)!=1:
            raise ValueError("Frozen geometry boundary differs")
        code=code.replace(old,new,1)
    scope=dict(__name__="f656n_independent_pair_screen",__file__=str(HERE/"geometria.py"))
    exec(compile(code,str(ORIGINAL),"exec"),scope)


if __name__=="__main__":
    main()

