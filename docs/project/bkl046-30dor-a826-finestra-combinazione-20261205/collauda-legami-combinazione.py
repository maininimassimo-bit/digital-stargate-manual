"""Exercise the combine custody check with simulated deliveries on real archived poses."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile

root,work,runtime=map(Path,sys.argv[1:])
sys.path.insert(0,str(runtime))
import numpy as np
from astropy.io import fits


def h(data):
    return sha256(data).hexdigest()


def write(path,data):
    path.write_bytes(json.dumps(data,sort_keys=True).encode())


hist=json.loads((work/"riscontro-pesatura.json").read_bytes())["rawInputOrder"]
assets=json.loads((root/"BKL046-30Dor-A826-scibasic-quattro-pose-20261205/ingressi-statici.json").read_bytes())["assets"]
plugin="a7ea7cbd63cb8e4b6c261f4ff870df7806f4eccc8696a1055844b8e021c7167a"
sha_reader="f341abbb324f79f432f2f7e1cfa28573e968f67b813aa07ccb89dacebddb02ed"
assert h((root/"BKL046-30Dor-A826-scipost-ingressi-20261205/ricevi-ingressi-scipost.py").read_bytes())==sha_reader
results={}
with tempfile.TemporaryDirectory(prefix="collaudo-legami-",dir=work) as base:
    tmp=Path(base)
    pairs=[]
    for i,record in enumerate(hist,1):
        de,ar=(tmp/f"{kind}-{i}" for kind in ("consegna","uscita"))
        de.mkdir()
        ar.mkdir()
        pairs.append((de,ar))
        roles=["PIXTABLE_OBJECT"]*24+["ASTROMETRY_WCS","EXTINCT_TABLE","FILTER_LIST","LSF_PROFILE",
                                     "STD_RESPONSE","STD_TELLURIC","SKY_LINES","SKY_CONTINUUM"]
        names=[f"PIXTABLE_OBJECT_0001-{n:02}.fits" for n in range(1,25)]+[f"{r}.fits" for r in roles[24:]]
        stage=record["raw"]+"_pst"
        static=fits.getheader(root/assets[record["raw"]+".fits"]["source"]["path"])
        primary=fits.PrimaryHDU()
        for key in ("DATE-OBS","EXPTIME","RA","DEC"):
            primary.header[key]=static[key]
        images=[fits.ImageHDU(np.array([.001,.002],dtype=np.float32),name=n) for n in ("xpos","ypos")]
        for image in images:
            image.header["BUNIT"]="rad"
        product=ar/"PIXTABLE_REDUCED_0001.fits"
        fits.HDUList([primary,*images]).writeto(product)
        payload=product.read_bytes()
        transfer=h(stage.encode())
        sidecars={"stage.sof":"".join(f"/mnt/dsg-scipost/input/{n} {r}\n" for n,r in zip(names,roles)),
                  "SHA256SUMS":"".join(f"{h(n.encode())}  {n}\n" for n in names)}
        for name,value in sidecars.items():
            (de/name).write_bytes(value.encode())
        delivery={"recipeArguments":["--skymethod=subtract-model","--save=individual,stacked,cube,skymodel",
                                     "--format=sdpCube"],"sidecarDigests":{n:h(v.encode()) for n,v in sidecars.items()},
                  "inputOrder":names,"stage":stage,"transfer":{"sha256":transfer}}
        write(de/"consegna.json",delivery)
        write(ar/"ingressi.json",{"stage":stage,"verifiedMembers":32,"pluginSha256":plugin,
                                 "transferSha256":transfer,"seedReceiptSha256":h((de/"consegna.json").read_bytes())})
        write(ar/"riscontro-scipost.json",{"stage":stage,"archiveContentVerified":True,"verifiedInputIfus":24,
                                        "inputTransferSha256":transfer,
                                        "products":{product.name:{"sha256":h(payload),"bytes":len(payload)}}})
        (ar/"exit-code.txt").write_text("0\n")
    def run(name,indexed,expected=None):
        target=tmp/(name+".json")
        command=[sys.executable,"-I","-S","-B",str(work/"lega-tabelle-combinazione.py"),
                 str(root),str(runtime),str(target)]
        for n,(de,ar) in indexed:
            command.extend(("--pose",str(n),str(de),str(ar)))
        result=subprocess.run(command,capture_output=True,text=True)
        if expected is not None:
            if result.returncode==0 or target.exists() or expected not in result.stderr:
                raise ValueError(f"{name} unexpectedly passed: {result.stderr}")
            results[name]={"rejected":True}
            return
        if result.returncode:
            raise RuntimeError(result.stderr)
        proof=json.loads(target.read_bytes())
        if ([row["raw"] for row in proof["orderedInputs"]]!=[row["raw"] for row in hist]
            or proof["cases"]["without1"]!=[2,3,4] or len(proof["cases"])!=5):
            raise ValueError("Incorrect ordered plan")
        results[name]={"verified":len(proof["orderedInputs"]),"cases":len(proof["cases"])}
    ordered=list(enumerate(pairs,1))
    run("ordered",ordered)
    run("missing",ordered[:-1],"Exactly one delivery")
    run("exchanged",list(enumerate([pairs[1],pairs[0],*pairs[2:]],1)),"wrong stage")
    de,ar=pairs[1]
    orig=(de/"consegna.json").read_bytes()
    sums=de/"SHA256SUMS"
    board=sums.read_text().splitlines()
    board[-1]="0"*64+"  SKY_CONTINUUM.fits"
    sums.write_bytes(("\n".join(board)+"\n").encode())
    changed=json.loads(orig)
    changed["sidecarDigests"]["SHA256SUMS"]=h(sums.read_bytes())
    write(de/"consegna.json",changed)
    evidence=json.loads((ar/"ingressi.json").read_bytes())
    evidence["seedReceiptSha256"]=h((de/"consegna.json").read_bytes())
    write(ar/"ingressi.json",evidence)
    run("differentSky",ordered,"different sky calibration")
with (work/"collaudo-legami-combinazione.json").open("x",encoding="utf-8",newline="\n") as out:
    json.dump({"scope":"simulated scipost payloads and archived original pose headers","cases":results},
               out,sort_keys=True,indent=2)
    out.write("\n")
print(json.dumps(results))