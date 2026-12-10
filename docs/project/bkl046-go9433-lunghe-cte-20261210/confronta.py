"""Reconcile FLT and FLC charge in the same fixed GO9433 long-exposure masks."""

from hashlib import file_digest,sha256
import json
from pathlib import Path
import runpy
import sys
from tempfile import TemporaryDirectory


ROOT=Path(__file__).resolve().parent
PLAN="06b44ae8919b42027ce948313ec1d54f5518ed1a696c80dd634aa08f3ebfe9a9"
UNION_CODE="5384208ea9656c194807c82f5ca64ba309800a5e0467f5906f83da0f5832c3af"
UNION="b1d15dd93b6608b672d96c179e38a36006a88dcd6c7bc3d9341edeb1bc8d0fb2"
HALO_CODE="984443af118ea96e76c4483574af82c3ddd016e5de40bc34a27521fad1c72ea1"
HALO="21a497e44d40d0a48b64beadddc099c1224856dd5cf2fa0f296c60b7f10f338b"
TRAIL="723ac490fa92bfc36460ed4e8d32980a38ad4c67b2c4c962465ea1bf759a5aa9"
EXPOSURES={1071:"j6mf01b1q",1079:"j6mf01b1q",284:"j6mf95l4q",1152:"j6mf95l4q"}
HEADERS=("ROOTNAME","EXPTIME","FILTER1","FILTER2","CCDGAIN","CCDAMP","DATE-OBS",
         "PCTECORR","PCTETAB","CAL_VER","BIASFILE","DARKFILE","PFLTFILE")


def checked(path,pin):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=pin:
        raise ValueError(f"{path.name} differs")
    return raw


def verify(path,pin):
    with path.open("rb") as file:
        if file_digest(file,"sha256").hexdigest()!=pin:
            raise ValueError(f"{path.name} bytes differ")


def frames(api,raw,archive,name,pins):
    fits,WCS=api["fits"],api["WCS"]
    leaf=name+"_flc.fits"
    verify(raw/leaf,pins[leaf])
    flt=fits.getheader(archive/"bkl046-ngc104-go9433-fits-v756"/(name+"_flt.fits"))
    with fits.open(raw/leaf,memmap=False) as image:
        flc=image[0].header
        expected=(name,340.0,"F606W","CLEAR2L",2)
        if any(tuple(h[key] for key in HEADERS[:5])!=expected for h in (flt,flc)):
            raise ValueError("Unexpected calibration product")
        if flt["PCTECORR"]=="COMPLETE" or flc["PCTECORR"]!="COMPLETE":
            raise ValueError("Unexpected CTE switch")
        headers={key:[flt.get(key),flc.get(key)] for key in HEADERS if flt.get(key)!=flc.get(key)}
        chips={}
        for ext in (1,2):
            science=image["SCI",ext]
            if science.header["BUNIT"].strip().upper()!="ELECTRONS":
                raise ValueError("Unexpected detector unit")
            chips[science.header["CCDCHIP"]]=(science.data,image["DQ",ext].data,WCS(science.header,image))
        return chips,headers


def compare(api,rough,points,data,flags,pam,wcs,frame,union_sums,read_added,expected):
    np=api["np"]
    corrected,dq,flc_wcs=frame
    peak=rough["projectedLongPeak"]
    world=wcs.all_pix2world([peak],0)
    implied=flc_wcs.all_world2pix(world,0,quiet=True,maxiter=30,tolerance=1e-5)[0]
    displacement=float(np.linalg.norm(implied-peak))
    if not np.isfinite(displacement) or displacement>1 or corrected.shape!=data.shape:
        raise ValueError("Unqualified change in detector coordinates")
    x,y=np.rint(peak).astype(int)
    disk={(x+dx,y+dy) for dx in range(-5,6) for dy in range(-5,6) if dx*dx+dy*dy<=25}
    component={tuple(point) for point in points}
    union=component|disk
    grown={(px+dx,py) for px,py in component for dx in range(-3,4)}
    halo=grown-union
    if len(halo)!=expected["addedPixels"]:
        raise ValueError("Frozen halo mask differs")
    bounds=min(x for x,_ in union|grown),max(x for x,_ in union|grown)
    baseline=read_added(np,halo,bounds,data,flags,pam,0)
    prior=expected["samples"][0]
    if baseline["status"]!="diagnostic-counts" or baseline["electrons"]!=prior["electrons"]:
        raise ValueError("Frozen halo charge differs")
    extra=read_added(np,halo,bounds,corrected,dq,pam,0)
    flc=union_sums(np,union,component,corrected,dq,pam)
    row={"wcsDisplacementPixels":displacement,"haloFlt":baseline,"haloFlc":extra,
         "unionDqChanged":sum(int(flags[y,x]!=dq[y,x]) for x,y in union),
         "haloDqChanged":sum(int(flags[y,x]!=dq[y,x]) for x,y in halo)}
    if flc is None or extra["status"]!="diagnostic-counts":
        return {**row,"status":"flc-background-refused"}
    row.update(status="diagnostic-counts",models={})
    for kind,charges in flc.items():
        corrected_union=sum(charges[key] for key in ("trail256","trailMixed","apertureClean"))
        raw_union=rough["models"][kind]["unionWithoutFlaggedApertureElectrons"]
        row["models"][kind]={"flcUnion":charges,"fltUnionElectrons":raw_union,
                             "flcUnionElectrons":corrected_union,"unionFlcToFlt":corrected_union/raw_union,
                             "unionFlcToScaledA8":corrected_union/rough["scaledA8Electrons"]}
    row["haloFlcToFlt"]=extra["electrons"]/baseline["electrons"]
    row["haloFlcToScaledA8"]=extra["electrons"]/rough["scaledA8Electrons"]
    return row


if __name__=="__main__":
    archive,raw,a8_path,runtime,output=map(Path,sys.argv[1:])
    checked(ROOT/"PROTOCOLLO.md",PLAN)
    union=ROOT.parent/"BKL046-GO9433-Unione-Apertura-Scia-20261210"
    halo=ROOT.parent/"BKL046-GO9433-Alone-Scie-20261210"
    code=checked(union/"misura.py",UNION_CODE).decode()
    checked(halo/"misura.py",HALO_CODE)
    helper=runpy.run_path(str(halo/"misura.py"))["read_added"]
    prior=json.loads(checked(halo/"riscontro-distanti-0.json",HALO))["regions"]
    expected={key:next(item for item in rows if item["axis"]=="row" and item["radius"]==3)
              for key,rows in prior.items()}
    pins=json.loads((ROOT/"impronte.json").read_bytes())
    boundary="        return evaluate(api["
    completion='                        wcs,offset,points,data,flags,pam,counts[ordinal])'
    if code.count(boundary)!=1 or code.count(completion)!=1:
        raise ValueError("Frozen union invocation differs")
    code=code.replace(boundary,"        result = evaluate(api[")
    code=code.replace(completion,completion+
                      '\n        result["cte"] = cte(api,ordinal,wcs,points,data,flags,pam,result,sums)\n        return result')
    cache={}
    base=json.loads(checked(union/"riscontro-0.json",UNION))
    trail=ROOT.parent/"BKL046-GO9433-Scie-Fondo-Bilaterale-20261210/riscontro.json"
    chips={row["ordinal"]:row["chip"] for row in json.loads(checked(trail,TRAIL))["observations"]}

    def cte(api,ordinal,wcs,points,data,flags,pam,result,sums):
        name=EXPOSURES[ordinal]
        if name not in cache:
            cache[name]=frames(api,raw,archive,name,pins)
        return compare(api,result,points,data,flags,pam,wcs,cache[name][0][chips[ordinal]],sums,helper,
                       expected[str(ordinal)])

    with TemporaryDirectory(prefix="go9433-long-flc-") as work:
        diagnostic=Path(work)/"riscontro.json"
        sys.argv=[str(union/"misura.py"),str(archive),str(a8_path),str(runtime),str(diagnostic)]
        exec(compile(code,str(union/"misura.py"),"exec"),
             {"__name__":"__main__","__file__":str(union/"misura.py"),"cte":cte})
        observed=json.loads(diagnostic.read_bytes())
    result={str(row["ordinal"]):row.pop("cte") for row in observed["rows"]}
    if observed!=base:
        raise ValueError("Frozen FLT result did not reproduce")
    report={"schema":"BKL046_GO9433_LONG_FLT_FLC_COMPARISON_V1","protocolSha256":PLAN,"flcImprints":pins,
            "headerDifferences":{name:value[1] for name,value in cache.items()},"regions":result,
            "longExposureLinearityValidated":False,"scientificClosures":0,"nativeExecutions":0}
    with output.open("x",encoding="utf-8",newline="\n") as file:
        json.dump(report,file,indent=2,sort_keys=True,allow_nan=False)
        file.write("\n")
    for ordinal,row in result.items():
        print(ordinal,row["status"],row["unionDqChanged"],row["haloDqChanged"],
              row.get("models",{}).get("median",{}).get("unionFlcToFlt"),row.get("haloFlcToFlt"))
