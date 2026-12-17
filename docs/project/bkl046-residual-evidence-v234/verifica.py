from collections import Counter
from hashlib import sha256
import json
from math import fsum, isclose, isfinite, sqrt
from pathlib import Path
from struct import unpack
import sys
from zipfile import ZipFile

INPUT="cbe45bac1b7f69364899eb2ac45175e352e36ad09b0b57c2c92c030cf4e9efd9"
ARCHIVE="a1331f2a9d30e58b193a69f4430854e4c96dca1e77abc07f27a32e7f9285d4d1"
PHASES=((0,0),(8,0),(0,8),(8,8),(4,12))
SIDES=(1,3,7)
FIRST=1
LAST=63

def h(raw):
    return sha256(raw).hexdigest()

def require(ok, reason):
    if not ok:
        raise ValueError(reason)

def snapshot(path):
    initial=path.lstat()
    require(path.resolve(strict=True)==path and initial.st_nlink==1 and not initial.st_file_attributes&0x400,
            "redirected or linked input "+path.name)
    raw=path.read_bytes()
    last=path.lstat()
    key=lambda stat:(stat.st_dev,stat.st_ino,stat.st_size,stat.st_mtime_ns,stat.st_birthtime_ns)
    require(key(initial)==key(last) and len(raw)==initial.st_size,"changed input "+path.name)
    return raw

def separable(delta,x16,y16):
    fx,fy=x16/16,y16/16
    one_x,one_y=1-fx,1-fy
    horizontal=[[one_x*delta[y*64+x]+fx*delta[y*64+x+1] for x in range(FIRST,LAST)] for y in range(FIRST,LAST+1)]
    return [[one_y*before+fy*after for before,after in zip(top,bottom,strict=True)]
            for top,bottom in zip(horizontal[:-1],horizontal[1:],strict=True)]

def v_area(rows,side):
    n=LAST-FIRST
    horizontal=[[fsum(row[x:x+side]) for x in range(0,n-side+1,side+2)] for row in rows]
    values=[fsum(horizontal[y+k][x] for k in range(side))
            for y in range(0,n-side+1,side+2) for x in range(len(horizontal[0]))]
    average=fsum(values)/len(values)
    return fsum((value-average)**2 for value in values)/(len(values)-1)

def verify(root, archive, mirrored, output):
    raw=snapshot(root/"manifest-scienza.json")
    require(h(raw)==INPUT and h(archive.read_bytes())==h(mirrored.read_bytes())==ARCHIVE,"manifest or archive pin differs")
    specification=json.loads(raw)
    require(specification["schema"]=="BKL046_IGAPS_PJSR_NUMERICAL_INPUTS_V1" and
            specification["geometry"]==[64,64] and specification["interior"]==[FIRST,LAST] and
            specification["apertureStride"]=="side+2" and not specification["nativeExecuted"],"input domain differs")
    counts=Counter()
    names=set()
    rows=[]
    with ZipFile(mirrored) as z:
        require(z.read("manifest-scienza.json")==raw,"mirror manifest differs")
        for case in specification["cases"]:
            pair=[]
            require(set(case["inputs"])=={"pointed","offset"},"unexpected input roles")
            for role in ("pointed","offset"):
                item=case["inputs"][role]
                leaf=item["name"]
                require(Path(leaf).name==leaf and leaf.endswith("-"+role+".f32") and leaf not in names,"input path or duplicate")
                names.add(leaf)
                block=snapshot(root/"ingressi"/leaf)
                require(len(block)==item["bytes"]==16384 and h(block)==item["sha256"] and
                        block==z.read("ingressi/"+leaf),"input bytes differ "+leaf)
                samples=unpack("<4096f",block)
                require(all(isfinite(value) and 0<value<1 for value in samples),"input sample outside range")
                pair.append(samples)
            delta=[a-b for a,b in zip(*pair,strict=True)]
            scale=case["decodeScale"]
            require(isfinite(scale) and scale>0,"invalid pair scale")
            relmax=0.0
            require([tuple(item["phase16"]) for item in case["reference"]]==list(PHASES),"missing phase")
            for record in case["reference"]:
                shifted=separable(delta,*record["phase16"])
                for side in SIDES:
                    expected=record["differenceVariance"][str(side)]
                    actual=v_area(shifted,side)*(scale*scale/2)
                    require(isfinite(expected) and expected>0 and
                            isclose(actual,expected,rel_tol=2e-11,abs_tol=1e-15),"variance mismatch "+case["id"])
                    relmax=max(relmax,abs(actual/expected-1))
            rows.append(dict(case=case["id"],field=case["field"],maxRelativeVarianceDelta=relmax))
            counts[case["field"]]+=1
        require(set(p.name for p in (root/"ingressi").iterdir())==names and len(names)==532,"local input set mismatch")
        require({leaf.removeprefix("ingressi/") for leaf in z.namelist() if leaf.startswith("ingressi/")}==names,
                "archive input set mismatch")
    require(sum(counts.values())==len(rows)==266 and len({row["case"] for row in rows})==266,"input coverage mismatch")
    report=dict(manifestSha256=INPUT,twoArchiveCopiesBytePinned=True,inputPlanes=len(names),
        cases=len(rows),fields=dict(counts),phases=len(PHASES),offlineVarianceComparisons=len(rows)*len(PHASES)*len(SIDES),
        maximumRelativeVarianceDelta=max(row["maxRelativeVarianceDelta"] for row in rows),
        rows=rows,nativeRuns=0,scientificClosures=0)
    with output.open("xb") as file:
        file.write((json.dumps(report,sort_keys=True,indent=2)+"\n").encode())
    print(json.dumps({key:value for key,value in report.items() if key!="rows"}))

if __name__=="__main__":
    verify(*map(Path,sys.argv[1:]))
