"""Compare repeatable same-coordinate high residuals in exact historical detector data."""
from decimal import Decimal
from hashlib import sha256
from pathlib import Path, PureWindowsPath
import json
import runpy
import sys
import struct
import xml.etree.ElementTree as ET

folder, work, material_root, runtime = map(Path, sys.argv[1:])
sys.path.insert(0,str(runtime))
import numpy as np


def pinned(path,want):
    data=path.read_bytes()
    if sha256(data).hexdigest()!=want:
        raise ValueError(f"Pin differs: {path.name}")
    return data


dark_reader=work/"BKL051-F06-dark-abbinati-settembre-M51-20261204"/"verifica.py"
dark_report_path=dark_reader.with_name("riscontro.json")
reader_digest="00307d090fbab4e3e1c5a78fcf3df1281b5a1ee93aaffbfb8da04d775a234206"
report_digest="7797116fa5195d6543194c58433363f62028dbb15d299f15f6b3c5bc52d63ab5"
pinned(dark_reader,reader_digest)
# Pin material, original header index and original payloads rather than trusting camera labels.
dark_ops=runpy.run_path(str(dark_reader))
dark_report=json.loads(pinned(dark_report_path,report_digest))
index=pinned(work/"dark695-fd-search-20261023-r1"/"dark-header-rows.jsonl",
             "a7ca7902e32949466beb7ae465304ee9d38d2ade29247858491dd92dc3eb0f7e")
rows=[json.loads(line) for line in index.splitlines()]
camera={"INSTRUME":"695A-M","IMAGETYP":"DARK","GAIN":"15","OFFSET":"132","XBINNING":"1",
        "YBINNING":"1","SET-TEMP":"-10.0"}
candidates=[r for r in rows if all(r["keywords"].get(k)==[v] for k,v in camera.items())]
if len(candidates)!=20:
    raise ValueError("Unexpected dark census")


def remove_background(frame):
    frame=frame.astype(np.float32)
    frame-=np.median(frame,axis=1,keepdims=True)
    frame-=np.median(frame,axis=0,keepdims=True)
    return frame


planes={}
for j, group in enumerate(dark_report["byFilter"]):
    exposure=Decimal(group["exposureSeconds"])
    chosen=sorted((r for r in candidates if Decimal(r["keywords"]["EXPTIME"][0])==exposure),
                  key=lambda r:r["keywords"]["DATE-OBS"][0])
    if len(chosen)!=5 or len(group["sourceFrames"])!=5:
        raise ValueError("Unexpected exact group")
    stack=[]
    for row,pin in zip(chosen,group["sourceFrames"]):
        image,digest=dark_ops["decode"](row,np)
        if pin["sha256"]!=digest or pin["headerSha256"]!=row["headerSha256"]:
            raise ValueError("Exact source pin differs")
        stack.append(remove_background(image))
    planes[f"September{j+1}"] = np.median(stack,axis=0)

material=json.loads(pinned(material_root/"material.json",
                  "c4a89d5fa979de38ac264d8cf619c44204cc35fdfc6fe7bd353d73a1bc1e8120"))
entry=material["calibrationContract"]
contract=json.loads(pinned(Path(entry["path"]),"4c01249f7ab22f0ae310bd247e2e614675734437fdf3021bcb0f6db4cba02a3b"))
refs={row["inputRef"]:row for row in contract["snapshot"]["rows"]}
prefix=PureWindowsPath("K:/DigitalStarGate/BKL051/work")
ns="{http://www.pixinsight.com/xisf}"
for ref in ("CAL-074","CAL-075"):
    row=refs[ref]
    path=work.joinpath(*PureWindowsPath(row["path"]).relative_to(prefix).parts)
    if path.resolve(strict=True)!=work.resolve(strict=True)/path.relative_to(work):
        raise ValueError("Original path differs")
    data=pinned(path,row["sha256"])
    n,reserved=struct.unpack_from("<II",data,8)
    if len(data)!=row["byteLength"] or data[:8]!=b"XISF0100" or reserved:
        raise ValueError("Original signature differs")
    image=ET.fromstring(data[16:16+n]).find(ns+"Image")
    a=image.attrib
    mode,offset,length=a["location"].split(":")
    if mode!="attachment" or int(length)!=2160*2752*2 or a["sampleFormat"]!="UInt16" or a.get("compression") or a.get("byteOrder","little")!="little":
        raise ValueError("Original layout differs")
    frame=np.frombuffer(data,dtype="<u2",count=2160*2752,offset=int(offset)).reshape(2160,2752)
    planes[ref]=remove_background(frame)

# Fixed interior tiles admit all negative shifts without detector wrap.
tiles=[(y,x) for y in (70,770,1470) for x in (70,735,1400,2065)]
side=600
top=96
shifts=((0,0),(19,23),(-23,19),(37,-29),(-31,-41))
rank={}

def order(plane,y,x):
    block=plane[y:y+side,x:x+side].ravel()
    ix=np.argpartition(block,-top)[-top:]
    threshold=float(np.min(block[ix]))
    if (block>threshold).sum()>=top:
        raise ValueError("Invalid top-tail threshold")
    strict=set(np.flatnonzero(block>threshold).tolist())
    tied=np.flatnonzero(block==threshold).tolist()
    deterministic=strict|set(tied[:top-len(strict)])
    return deterministic,strict,strict|set(tied),len(tied)


for name,plane in planes.items():
    for location in tiles:
        y,x=location
        for dy,dx in shifts:
            rank[name,location,dy,dx]=order(plane,y+dy,x+dx)


def compare(first,second):
    by_tile=[]
    for loc in tiles:
        baseline,a_strict,a_possible,tie=rank[first,loc,0,0]
        results=[]
        bounds=[]
        max_tie=tie
        for dy,dx in shifts:
            compare_set,b_strict,b_possible,ties=rank[second,loc,dy,dx]
            max_tie=max(ties,max_tie)
            chosen=len(baseline&compare_set)
            bound=[len(a_strict&b_strict),min(top,len(a_possible&b_possible))]
            if not bound[0]<=chosen<=bound[1]:
                raise ValueError("Deterministic rank outside tie bounds")
            results.append(chosen)
            bounds.append(bound)
        by_tile.append(dict(tileYX=list(loc),sameCoordinate=results[0],
                            shiftedControl=results[1:],maxTiesAtBoundary=max_tie,bounds=bounds))
    return dict(first=first,second=second,totals=[sum(t["sameCoordinate"] for t in by_tile),
             *[sum(t["shiftedControl"][i] for t in by_tile) for i in range(len(shifts)-1)]],
                tieBoundsByShift=[[sum(t["bounds"][i][j] for t in by_tile) for j in (0,1)]
                                  for i in range(len(shifts))], tiles=by_tile)


names=list(planes)
results=[compare(first,second) for i,first in enumerate(names) for second in names[i+1:]]
record=dict(
    schema="BKL051_F06_HISTORICAL_DETECTOR_COORDINATE_PERSISTENCE_V2",
    darkReaderSha256=reader_digest,darkReportSha256=report_digest,
    tileSide=side,topPerTile=top,pixelsSelectedPerImage=top*len(tiles),shiftYX=shifts,
    levelsRemoved="independent full-frame row median then column median",
    comparisons=results,samePhysicalSerialAttested=False,
    nativeAdmissionRequested=False,PixInsightStarted=False
)
with (folder/"riscontro-pixel-persistenti-limiti.json").open("x",encoding="utf-8",newline="\n") as out:
    print(json.dumps(record,indent=2,sort_keys=True),file=out)
print(json.dumps([[r["first"],r["second"],r["totals"],r["tieBoundsByShift"]] for r in results]))