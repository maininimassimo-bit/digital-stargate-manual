
import ast, math, sys, json
from hashlib import file_digest,sha256
from pathlib import Path
from statistics import median
import numpy as np

base,observed_file,screen=map(Path,sys.argv[1:])
def load(path,pin):
    data=path.read_bytes()
    assert sha256(data).hexdigest()==pin,path
    return data
observed=json.loads(load(observed_file,"6e3cd13ebe30b23492750acf5563446c0774264f620053311e998ddab45e9736"))
source=load(screen,"2130da9dd4f42a0911ca1369203c583a4608bcd0a03a9bb6de11ce6e27161285")
assert len(observed["pairs"])==11

def fits_map(file,pin,root):
    with file.open("rb") as f:
        assert file_digest(f,"sha256").hexdigest()==pin
        f.seek(0)
        planes={}
        while f.tell()<file.stat().st_size:
            fields={}
            end=False
            while not end:
                chunk=f.read(2880)
                assert len(chunk)==2880
                for i in range(0,2880,80):
                    row=chunk[i:i+80].decode("ascii"); key=row[:8].strip()
                    if key=="END":
                        end=True
                        break
                    if row[8:10]=="= ":
                        v=row[10:].strip()
                        fields[key]=v.split("'",2)[1].strip() if v.startswith("'") else v.split("/",1)[0].strip()
            axes=int(fields["NAXIS"])
            size=math.prod(int(fields[f"NAXIS{i}"]) for i in range(1,axes+1)) if axes else 0
            bytes_=(size+int(fields.get("PCOUNT",0)))*abs(int(fields["BITPIX"]))//8*int(fields.get("GCOUNT",1))
            hdr=fields.get("EXTNAME")
            if not planes and f.tell()<=23040 and not hdr:
                assert fields["ROOTNAME"].lower()==root and float(fields["EXPTIME"])==10.0
            if hdr in ("SCI","ERR","DQ"):
                assert (fields["NAXIS1"],fields["NAXIS2"])==("4096","2048")
                assert float(fields.get("BSCALE",1))==1 and float(fields.get("BZERO",0))==0
                dtype={"SCI":">f4","ERR":">f4","DQ":">i2"}[hdr]
                assert int(fields["BITPIX"])==(16 if hdr=="DQ" else -32)
                planes[(hdr,int(fields["EXTVER"]))]=np.memmap(file,dtype=dtype,mode="r",offset=f.tell(),shape=(2048,4096))
            f.seek((bytes_+2879)//2880*2880,1)
    assert len(planes)==6
    return planes

visits=[
 ("visit01","j6mf01b0q","c5419f015e6e6c415cfa68d8cbad3be55e527c4f25dc064d0c558be0d42a2812","sourceExtension","first"),
 ("visit95","j6mf95l3q","5bf9ca2cf91c5b28df790c5a66ff415dcddc4fa2ef94721b3539512471d3e412","targetExtension","second"),
]


side=16
yy,xx=np.mgrid[-side:side+1,-side:side+1]
rsq=xx*xx+yy*yy
context=dict(np=np,side=side,rsq=rsq,tiny=rsq<=4)
node,=[item for item in ast.parse(source).body if isinstance(item,ast.FunctionDef) and item.name=="local_neighbours"]
exec(compile(ast.Module(body=[node],type_ignores=[]),"frozen-neighbour-screen","exec"),context)
screen_case=context["local_neighbours"]
images={visit:fits_map(base/(root+"_flt.fits"),input_pin,root) for visit,root,input_pin,_,_ in visits}
requirements={("original",None),("cap85",0.85),("cap55",0.55)}
annulus=(rsq>=100)&(rsq<=225)
footprint=rsq<=100
rows=[]
for pair in observed["pairs"]:
    for visit in ("visit01","visit95"):
        current=pair[visit]
        points=current["points"]
        primary=pair["sourceOrdinals"].index(current["hotterSourceOrdinal"])
        anchor,other=points[primary],points[1-primary]
        chip=anchor["extension"]
        assert chip==other["extension"]
        x,y=anchor["pixel"]
        xo,yo=other["pixel"]
        mask=np.s_[y-side:y+side+1,x-side:x+side+1]
        pixels=np.asarray(images[visit]["SCI",chip][mask],dtype=np.float64)
        dq=images[visit]["DQ",chip][mask]
        errors=images[visit]["ERR",chip][mask]
        assert pixels.shape==dq.shape==errors.shape==rsq.shape
        valid=annulus&(dq==0)&np.isfinite(pixels)
        assert np.count_nonzero(valid)>=0.9*annulus.sum()
        background=round(float(np.median(pixels[valid])),12)
        amplitude=pixels[side,side]-background
        assert amplitude>0
        companion=[xo-x,yo-y]
        for name,cap in sorted(requirements):
            input_image=pixels if cap is None else np.minimum(pixels,background+amplitude*cap)
            found=[p for p in screen_case(input_image,dq,errors,footprint,background)
                   if p["dq"]==0 and p["relativeCoreFlux"]>=0.02]
            exact=[p for p in found if p["offsetPixels"]==companion]
            rows.append(dict(pair=pair["sourceOrdinals"],visit=visit,condition=name,distancePixels=current["distancePixels"],
                             expectedCompanionOffset=companion,reportedCompanion=bool(exact),
                             unrelatedPeaks=len(found)-len(exact)))
summary={}
for name,cap in sorted(requirements):
    subset=[r for r in rows if r["condition"]==name]
    assert len(subset)==22
    summary[name]=dict(observations=len(subset),exactCompanions=sum(r["reportedCompanion"] for r in subset),
                       pairsDetectedBothVisits=sum(sum(r["reportedCompanion"] and r["pair"]==p["sourceOrdinals"]
                                                     for r in subset)==2 for p in observed["pairs"]),
                       otherCandidatePeaks=sum(r["unrelatedPeaks"] for r in subset))
result=dict(schema="BKL046_GO9433_OBSERVED_PAIR_SCREEN_V1",screenSha256=sha256(source).hexdigest(),
            knownPairs=11,referenceRecordedInBothVisits=True,rows=rows,summary=summary,
            nativeRun=False,detectorSaturationModeled=False,scientificClosures=0)
print(json.dumps(result,sort_keys=True,separators=(",",":")))
