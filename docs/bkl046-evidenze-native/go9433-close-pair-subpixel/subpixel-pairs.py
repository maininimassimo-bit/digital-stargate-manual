SCREEN_PIN="2130da9dd4f42a0911ca1369203c583a4608bcd0a03a9bb6de11ce6e27161285"

import ast, math, sys, json
from hashlib import file_digest,sha256
from pathlib import Path
from statistics import median
import numpy as np

base,matches,ledger,screen=map(Path,sys.argv[1:])
def load(path,pin):
    data=path.read_bytes()
    assert sha256(data).hexdigest()==pin,path
    return data
match_data=json.loads(load(matches,"874637bb82c91657f9f8e46c79da85bc8ec68a1c8485c149a6dd1b5491bb8160"))
photometry=json.loads(load(ledger,"4d8edb3dc8ac871446fc1383db8514eb098f7b371a555e1d66fbdf76e8fd2b7c"))
source=load(screen,SCREEN_PIN)
pairs=[r for r in match_data["sources"] if not (r["firstCoreFlags"]|r["secondCoreFlags"])]
assert len(pairs)==len(photometry["sources"])==1682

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
            if hdr in ("SCI","DQ"):
                assert (fields["NAXIS1"],fields["NAXIS2"])==("4096","2048")
                assert float(fields.get("BSCALE",1))==1 and float(fields.get("BZERO",0))==0
                dtype={"SCI":">f4","DQ":">i2"}[hdr]
                assert int(fields["BITPIX"])==(-32 if hdr=="SCI" else 16)
                planes[(hdr,int(fields["EXTVER"]))]=np.memmap(file,dtype=dtype,mode="r",offset=f.tell(),shape=(2048,4096))
            f.seek((bytes_+2879)//2880*2880,1)
    assert len(planes)==4
    return planes

visits=[
 ("visit01","j6mf01b0q","c5419f015e6e6c415cfa68d8cbad3be55e527c4f25dc064d0c558be0d42a2812","sourceExtension","first"),
 ("visit95","j6mf95l3q","5bf9ca2cf91c5b28df790c5a66ff415dcddc4fa2ef94721b3539512471d3e412","targetExtension","second"),
]
y,x=np.mgrid[-9:10,-9:10]
r2=x*x+y*y
apod=np.clip((8-np.sqrt(r2))/2,0,1)
templates=[]
for visit,root,input_pin,ext,prefix in visits:
    fits=fits_map(base/(root+"_flt.fits"),input_pin,root)
    for chip in (1,2):
        ranked=[]
        for row in photometry["sources"]:
            p=pairs[row["sourceOrdinal"]]
            prior=row[visit]
            if p[ext]!=chip or prior["status"]!="SATURATED_CORE" or any(
                n["relativeCoreFlux"]>=0.02 for n in prior["neighbourPeaks"]):
                continue
            xc,yc=p[prefix+"PeakPixel"]
            if not (9<=xc<4087 and 9<=yc<2039):
                continue
            sl=np.s_[yc-9:yc+10,xc-9:xc+10]
            tile=np.asarray(fits["SCI",chip][sl],dtype=np.float64)
            dq=fits["DQ",chip][sl]
            if not np.isfinite(tile).all() or np.any(dq[r2<=64]):
                continue
            sky=np.median(tile[(r2>=81)&(dq==0)])
            psf=np.maximum(tile-sky,0)*apod
            if not psf.sum()>0 or np.argmax(psf)!=9*19+9:
                continue
            sigma=float(1.4826*np.median(np.abs(tile[(r2>=81)&(dq==0)]-sky)))
            ranked.append((float(p[prefix+"PeakAboveSky"]),row["sourceOrdinal"],psf/psf.sum(),[xc,yc],sigma))
        assert ranked,(visit,chip)
        peak,ordinal,psf,pos,sigma=max(ranked,key=lambda a:(a[0],-a[1]))
        templates.append((dict(visit=visit,root=root,extension=chip,sourceOrdinal=ordinal,peakAboveSky=peak,xy=pos,backgroundMadSigmaElectrons=sigma,
                               sha256=sha256(psf.astype("<f8").tobytes()).hexdigest()),psf))
side=16
yy,xx=np.mgrid[-side:side+1,-side:side+1]
rsq=xx*xx+yy*yy
context=dict(np=np,side=side,rsq=rsq,tiny=rsq<=4)
node,= [item for item in ast.parse(source).body if isinstance(item,ast.FunctionDef) and item.name=="local_neighbours"]
exec(compile(ast.Module(body=[node],type_ignores=[]),"frozen-neighbour-screen","exec"),context)
screen_case=context["local_neighbours"]
noise=np.full(rsq.shape,3.)
dq=np.zeros(rsq.shape,dtype=np.uint16)
footprint=rsq<=100
def place(tile,dx,dy):
    canvas=np.zeros(rsq.shape)
    canvas[side+dy-9:side+dy+10,side+dx-9:side+dx+10]=tile
    return canvas

def shift(tile,dx,dy):
    x=math.floor(dx)
    y=math.floor(dy)
    fx=dx-x
    fy=dy-y
    shifted=((1-fx)*(1-fy)*place(tile,x,y)+fx*(1-fy)*place(tile,x+1,y)+
             (1-fx)*fy*place(tile,x,y+1)+fx*fy*place(tile,x+1,y+1))
    assert abs(float(shifted.sum())-1)<1e-12
    return shifted

out=[]
ratios=(0.02,0.05,0.10,0.25,0.50,1.00)
separations=(2.25,2.75,3.25,3.75,4.5,6.0)
rng=np.random.default_rng(20261203)
for index,(asset,psf) in enumerate(templates):
    primary=place(psf,0,0)*30000
    secondary=templates[(index+2)%len(templates)][1]
    sigma=asset["backgroundMadSigmaElectrons"]
    assert sigma>0 and math.isfinite(sigma)
    cases=[(0.,0.,0.)]
    for distance in separations:
        for ratio in ratios:
            cases.extend([(distance,0.,ratio),(0.,distance,ratio)])
    for dx,dy,ratio in cases:
        full=primary+shift(secondary,dx,dy)*(30000*ratio) if ratio else primary
        errors=np.sqrt(full+sigma*sigma)
        for trial in range(3):
            # Paired unclipped and clipped cases receive exactly the same noise field.
            realized=rng.poisson(full).astype(np.float64)+rng.normal(0,sigma,size=rsq.shape)
            for strength in (None,0.55):
                trial_data=np.minimum(realized,float(primary.max()*strength)) if strength else realized
                neighbours=[p for p in screen_case(trial_data,dq,errors,footprint,0)
                            if p["dq"]==0 and p["relativeCoreFlux"]>=0.02]
                valid=[p for p in neighbours if ratio and (p["offsetPixels"][0]-dx)**2+(p["offsetPixels"][1]-dy)**2<=1]
                out.append(dict(template=index,offset=[dx,dy],injectedFluxRatio=ratio,trial=trial,
                                clippedAtPrimaryPeakFraction=strength,foundCompanion=bool(valid),
                                falsePeaks=len(neighbours)-len(valid)))
summary={}
def counts(rows):
    return dict(total=len(rows),detected=sum(r["foundCompanion"] for r in rows),
                withUnassociatedPeaks=sum(r["falsePeaks"]>0 for r in rows))
for clipped,label in ((None,"unclipped"),(0.55,"clipped")):
    sub=[r for r in out if r["clippedAtPrimaryPeakFraction"]==clipped]
    grouped={}
    for distance in separations:
        rows=[r for r in sub if max(r["offset"])==distance]
        grouped[str(distance)]=counts(rows)
    summary[label]={"pairsBySeparation":grouped,"singleStarControls":counts([r for r in sub if not r["injectedFluxRatio"]])}
result=dict(schema="BKL046_GO9433_PAIR_SCREEN_SUBPIXEL_CONTROLS_V1",screenSha256=sha256(source).hexdigest(),
            scope="Bilinear subpixel shifts with simulated Poisson and sky noise from empirical scale",
            templates=[row for row,_ in templates],cases=out,summary=summary,rngSeed=20261203,
            nativeRun=False,observationOfRealCompanion=False,scientificClosures=0)
print(json.dumps(result,sort_keys=True,separators=(",",":")))
