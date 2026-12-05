from hashlib import sha256
import json
from pathlib import Path
import sys
import warnings

ROOT=Path(__file__).parent
CORE=Path("O:/BKL046-DECam-flat-raw-v310/calcola.py")
RAW=Path("O:/BKL046-DECam-fotometria-raw-v312/calcola.py")

def require(test,reason):
    if not test:
        raise ValueError(reason)

def pinned(path,pin):
    data=path.read_bytes()
    require(sha256(data).hexdigest()==pin,f"Pin differs: {path}")
    return data

def verified_prefix(path,digest,marker):
    code=pinned(path,digest).decode().split(marker,1)
    require(len(code)==2,"Pinned helper boundary missing")
    scope={"__file__":str(path),"__name__":"pinned_helpers"}
    exec(compile(code[0],str(path),"exec"),scope)
    return scope

plan=json.loads(pinned(ROOT/"protocollo.json","ac57876896d7a1c9137769b80948e8629ebecf267bc0488f7885f841f34a1147"))
manifest=json.loads(pinned(ROOT/"acquisizione.json","43371d43a3ff8d5a5c519ad6c128c6253a40db34fa829584cbe7858648fca61b"))
for name,digest in manifest.items():
    pinned(ROOT/name,digest)
core=verified_prefix(CORE,"85eda7b88389e197ef8511f6d68b3150b8984435294f006c5d9a1338e363e6a5","\nplan=json.loads")
raw=verified_prefix(RAW,"1ce2d05b03a5cd8e8f7e8e4cf0d89d9e92caad5e04e6d3e7be4397122b8934b3","\nmaster_path=")
np,fits=core["np"],core["fits"]
lap,normalized,rank=[core[k] for k in ("lap","normalized","rank")]
ids={"bias":"25010e3eca002ee401511356a1d89a5b","zero1":"13cf3a5c54ad7b5ba8d75b169a1ba4a7","zero2":"22ce408e6210f0921ecb3229a22dcd48"}

def read_metadata(filename):
    return json.loads((ROOT/filename).read_bytes())

objects=sorted((r["archive_filename"],r["md5sum"]) for r in read_metadata("raw-zero-intervallo.reply.json")[1:]
               if r["archive_filename"].split("/")[-1].startswith("c4d_140715_19"))
require(len(objects)==4 and (objects[0][1],objects[-1][1])==(ids["zero1"],ids["zero2"]),"Raw zero control identity differs")
master_product,=[r for r in read_metadata("bias-nottata-intervallo.reply.json")[1:] if r["md5sum"]==ids["bias"]]
require(master_product["proc_type"]=="mastercal" and master_product["prod_type"]=="image" and master_product["obs_type"]=="zero","Wrong master archive class")

def read(label):
    metadata,=[r for r in read_metadata(label+".hdu.reply.json")[1:] if r.get("hdu:EXTNAME")=="S12"]
    require(metadata["md5sum"]==ids[label] and metadata["hdu:CCDNUM"]==23,"S12 catalogue identity differs")
    path=ROOT/(label+"-S12.fits")
    require(path.stat().st_size%2880==0,"Truncated FITS record")
    with fits.open(path,memmap=False,disable_image_compression=True) as stored:
        checksums=[{"checksum":v.verify_checksum(),"datasum":v.verify_datasum()} for v in stored]
        require(all(v["datasum"]==1 for v in checksums),"Stored FITS data checksum differs")
    with warnings.catch_warnings():
        warnings.filterwarnings("error",message="File may have been truncated.*")
        with fits.open(path,memmap=False) as f:
            a=f["S12"]
            require(f[0].header["OBSTYPE"]=="zero" and len(f)==2 and a.header["CCDNUM"]==23,"FITS metadata differs")
            require(a.shape==(metadata["hdu:NAXIS2"],metadata["hdu:NAXIS1"]),"FITS shape differs")
            fields={k:a.header[k] for k in ("CCDNUM","DETECTOR","DETSEC")}
            backing={"sha256":manifest[path.name],"archiveMd5":ids[label],"checksums":checksums,"detector":fields,
                     "fitsFilename":f[0].header["FILENAME"]}
            if label=="bias":
                require(f[0].header["FILENAME"]==f[0].header["PLFNAME"]==plan["historicalBiasFilename"],"Pipeline master differs")
                return a.data.astype(float),backing
            values,_=raw["reduce_amplifiers"](a.data,a.header)
            return values,backing

bias,meta=read("bias")
reference_bias={}
for visit in raw["coords"]:
    with raw["images"]["opened"](visit,"sci") as f:
        name=f["S12"].header["BIASFIL"]
        require(name==plan["historicalBiasFilename"]+"[S12]","Archived science uses other master")
        reference_bias[visit]=name

regions=[[(y,x) for x in (128,512,1280,1664)] for y in (512,2816)]
high=lap(bias)
patterns=[[normalized(high[y:y+128,x:x+128]) for y,x in patches] for patches in regions]
results={}
for label in ("zero1","zero2"):
    active,entry=read(label)
    require(entry["detector"]==meta["detector"],"Raw zero physical detector differs")
    margin=tuple(a-b for a,b in zip(active.shape,bias.shape,strict=True))
    require(margin==(8,8),"Unexpected raw/master dimensions")
    candidates,top=rank(active,margin,regions,patterns)
    results[label]={**entry,"tested":len(candidates),"topByBand":top,"candidates":candidates}
positions={(v["best"]["dx"],v["best"]["dy"],v["best"]["flipX"],v["best"]["flipY"])
           for r in results.values() for v in r["topByBand"]}
supported=(len(positions)==1 and all(v["margin"]>=.04 and v["best"]["scoreByBand"][i]>=.15
          for r in results.values() for i,v in enumerate(r["topByBand"])))
report={"schema":plan["schema"], "master":meta,"visits":reference_bias,"rawControls":results,
        "placementDxDyFlipXFlipY":list(next(iter(positions))) if supported else None,
        "geometryQualified":supported,"biasApplied":False,"scientificClosures":0}
with (ROOT / sys.argv[1]).open("x", encoding="utf-8", newline="\n") as out:
    out.write(json.dumps(report,indent=2,sort_keys=True,allow_nan=False)+"\n")
