
import math, sys, json
from hashlib import file_digest,sha256
from pathlib import Path
from statistics import median
import numpy as np

base,matches,ledger=map(Path,sys.argv[1:])
def load(path,pin):
    data=path.read_bytes()
    assert sha256(data).hexdigest()==pin,path
    return data
match_data=json.loads(load(matches,"874637bb82c91657f9f8e46c79da85bc8ec68a1c8485c149a6dd1b5491bb8160"))
photometry=json.loads(load(ledger,"4d8edb3dc8ac871446fc1383db8514eb098f7b371a555e1d66fbdf76e8fd2b7c"))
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

def nearest(which,ext):
    pts=np.asarray([r[which] for r in pairs])
    chips=np.asarray([r[ext] for r in pairs])
    answer=np.full(len(pairs),-1)
    distances=np.full(len(pairs),np.inf)
    for begin in range(0,len(pairs),64):
        ii=np.arange(begin,min(begin+64,len(pairs)))
        plane=np.sum((pts[ii,None]-pts[None,:])**2,axis=2)
        plane[chips[ii,None]!=chips[None,:]]=np.inf
        plane[np.arange(len(ii)),ii]=np.inf
        best=np.argmin(plane,axis=1)
        answer[ii]=best
        distances[ii]=np.sqrt(plane[np.arange(len(ii)),best])
    return answer,distances

a,da=nearest("first","sourceExtension")
b,db=nearest("second","targetExtension")
images={}
for visit,root,input_pin,ext,prefix in visits:
    images[visit]=fits_map(base/(root+"_flt.fits"),input_pin,root)
def point(row,visit,ext,prefix):
    x,y=row[prefix+"PeakPixel"]
    image=images[visit]["SCI",row[ext]][y-1:y+2,x-1:x+2]
    dq=images[visit]["DQ",row[ext]][y-1:y+2,x-1:x+2]
    assert image.shape==dq.shape==(3,3) and np.isfinite(image).all()
    assert np.count_nonzero(image>=image[1,1])==1
    assert np.all(dq==0)
    return dict(pixel=[x,y],peakAboveSkyElectrons=row[prefix+"PeakAboveSky"],
                measuredCenter=row[prefix],extension=row[ext])
out=[]
for i in range(len(pairs)):
    j=int(a[i])
    if not (i<j and int(a[j])==i and int(b[i])==j and int(b[j])==i):
        continue
    if not (2.5<=da[i]<=6 and 2.5<=db[i]<=6 and abs(da[i]-db[i])<=.5):
        continue
    row=dict(sourceOrdinals=[i,j],candidateResolvedInBoth=True)
    for visit,root,input_pin,ext,prefix in visits:
        points=[point(pairs[k],visit,ext,prefix) for k in (i,j)]
        distances=da if visit=="visit01" else db
        peaks=[p["peakAboveSkyElectrons"] for p in points]
        row[visit]=dict(root=root,distancePixels=float(distances[i]),points=points,
                        weakerToStrongerPeakRatio=min(peaks)/max(peaks),
                        hotterSourceOrdinal=[i,j][peaks[1]>peaks[0]])
    row["peakOrderingAgrees"]=row["visit01"]["hotterSourceOrdinal"]==row["visit95"]["hotterSourceOrdinal"]
    out.append(row)
assert out and len({i for r in out for i in r["sourceOrdinals"]})==2*len(out)
gaps=[abs(r["visit01"]["distancePixels"]-r["visit95"]["distancePixels"]) for r in out]
result=dict(schema="BKL046_GO9433_REPEAT_RESOLVED_NEIGHBOURS_V1",selectedMatchedSources=len(pairs),
            pairs=out,counts=dict(pairs=len(out),sources=2*len(out),agreeingPeakOrder=sum(r["peakOrderingAgrees"] for r in out),
                                  withinFourPixelsBoth=sum(max(r["visit01"]["distancePixels"],r["visit95"]["distancePixels"])<4 for r in out)),
            medianAbsoluteSeparationDifferencePixels=median(gaps),
            minimumObservedSeparationPixels=min(min(r["visit01"]["distancePixels"],r["visit95"]["distancePixels"]) for r in out),
            nativeRun=False,unresolvedCompletenessEstablished=False,scientificClosures=0)
print(json.dumps(result,sort_keys=True,separators=(",",":")))
