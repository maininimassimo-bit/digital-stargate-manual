"""Import exact evidence from the verified v365-to-v366 GitHub interval."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha1,sha256
import base64
import json
from pathlib import Path
import subprocess

ROOT=Path(__file__).parent
REPO="maininimassimo-bit/digital-stargate-manual"
BASE="b202e6c4fefb77af7d055aab744132a13f1908e8"
HEAD="fc8d5f318c69f81b5ce15d2b2332f32eada2a579"
TECHNICAL=[
    ("resume","8eb60baa243ce2e9d8bf5527bfabe4344b2c4c65","r18-signed-actual-witness-resume"),
    ("persist","8941238b6d8344f6eb455a7a958acdc909866e79","r18-signed-evidence-controller-restart"),
    ("lock","4e17f2acb55cc50233154f75c19ef298940fd491","r18-locked-recovery"),
    ("handle","4a310b7f5241ce9bdbb5deed57156b93281e6f81","r18-inherited-lock-recovery"),
    ("sender","f30347371cac3afb0252168b1afd634537d5fa5a","r18-sender-bound-recovery"),
    ("preflight","8aea9f2520b7fb0dfdc1a2ccb512abcde0453df2","r18-r2-common-operational-preflight"),
    ("issuer","d9d931b7b4df2a5239f6ca8c16fe55fe5790aba2","r18-r2-common-role-issuer"),
]
SCIENCE=[
    ("wide","6fdeca1a1872c774780c51013c66f6c41fc3d950","ztf-m20-empirical-psf-wide",["riscontro","sintesi"]),
    ("epochs","e22060fa4c05183465232459854a55524b54230c","ztf-fixed-psf-epoch-transfer",
     ["riscontro-originale","riscontro-esplorativo"]),
    ("coverage",HEAD,"ztf-expanded-cutout-coverage",["riscontro","acquisizione","recupero"]),
]

def gh(endpoint):
    return json.loads(subprocess.run(["gh","api",endpoint],capture_output=True,check=True,timeout=25).stdout)

def source(spec):
    name,commit,leaf=spec
    entry=gh(f"repos/{REPO}/contents/{leaf}?ref={commit}")
    raw=base64.b64decode("".join(entry["content"].split()),validate=True)
    blob=sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest()
    if entry["size"]!=len(raw) or entry["sha"]!=blob or entry["path"]!=leaf:
        raise ValueError(f"Git blob differs: {name}")
    file=name+".json"
    with (ROOT/"fonti"/file).open("xb") as output:
        output.write(raw)
    return dict(name=name,file=file,commit=commit,path=leaf,bytes=len(raw),sha256=sha256(raw).hexdigest(),gitBlob=blob)

def main():
    span=gh(f"repos/{REPO}/compare/{BASE}...{HEAD}")
    order=[row[1] for row in TECHNICAL+SCIENCE]
    if (span["ahead_by"],span["behind_by"],[row["sha"] for row in span["commits"]])!=(10,0,order):
        raise ValueError("Unexpected branch history")
    prev=BASE
    lineage=[]
    for row in span["commits"]:
        if [p["sha"] for p in row["parents"]]!=[prev]:
            raise ValueError("Nonlinear evidence history")
        lineage.append(dict(commit=row["sha"],parent=prev,message=row["commit"]["message"]))
        prev=row["sha"]
    prefix="docs/project/bkl046-"
    roster=[("knowledge",BASE,prefix+"rendiconto-v365/finali/conoscenza-v365.json"),
            ("ledger",BASE,prefix+"rendiconto-v365/finali/rendiconto-v365.json")]
    for name,commit,folder in TECHNICAL:
        for suffix,filename in (("","riscontro"),("-arb","ARB-tecnica"),("-rq","RQ-tecnica")):
            roster.append((name+suffix,commit,prefix+folder+"-20261208/"+filename+".json"))
    for name,commit,folder,files in SCIENCE:
        for filename in files:
            roster.append((name+"-"+filename,commit,prefix+folder+"-20261208/"+filename+".json"))
    for name,filename in (("preflight-test","collaudo-riscontro"),("preflight-body","arb-body-to-sign")):
        roster.append((name,TECHNICAL[-2][1],
                       prefix+TECHNICAL[-2][2]+"-20261208/"+filename+".json"))
    changed={row["filename"] for row in span["files"]}
    if any(commit!=BASE and leaf not in changed for _,commit,leaf in roster):
        raise ValueError("A source is outside the verified interval")
    (ROOT/"fonti").mkdir()
    with ThreadPoolExecutor(max_workers=5) as pool:
        pins=list(pool.map(source,roster))
    with (ROOT/"fonti.json").open("x",encoding="utf-8",newline="\n") as out:
        json.dump({"repository":REPO,"base":BASE,"head":HEAD,"lineage":lineage,"files":pins},
                  out,indent=2,sort_keys=True)
        out.write("\n")
    print("SOURCES",len(pins))

if __name__=="__main__":
    main()