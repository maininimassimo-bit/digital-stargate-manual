from hashlib import sha256
import json
from pathlib import Path
import sys

STORE, LOCAL, DEPS, OUT = map(Path, sys.argv[1:])
EXPERIMENT = {
    "fields":["Orion","M20"],
    "scenarios":["identity","position_only","offset_and_gain","full"],
    "kernels":["bilinear","cubicKeys"],
    "blocksPerAxis":4,
    "commonDQAllowMask":2050,
    "xShiftCenterPx":0.028,
    "yShiftCenterPx":-0.032,
    "xShiftField":[0.035,-0.027],
    "yShiftField":[0.024,0.038],
    "gainCenter":0.005,
    "gainField":[0.007,-0.009],
    "backgroundAmplitudeDn":[32,16],
    "backgroundPeriodsPx":[79,143],
}


def sha(raw):
    return sha256(raw).hexdigest()


def read(path,pin):
    data=path.read_bytes()
    if sha(data)!=pin:
        raise ValueError(f"Pin differs for {path.name}")
    return data


def write(path,value):
    raw=(json.dumps(value,indent=2,sort_keys=True,allow_nan=False)+"\n").encode()
    with path.open("xb") as stream:
        stream.write(raw)
    return sha(raw)


def transform(base):
    def edit(old,new):
        nonlocal base
        if base.count(old)!=1:
            raise ValueError(f"Oracle assembly seam differs: {old}")
        base=base.replace(old,new)
    edit('                    "medianEstimatedGainPercent":float(np.median(amp)*100)}',
        '''                    "medianEstimatedGainPercent":float(np.median(amp)*100)}
            if name=="shiftAndCurvature":
                stats["sectorGainErrorP95Pp"]=by_sector(error)''')
    edit('                truth=np.asarray([dx,dy])','                truth=np.array([dx,dy]).T')
    edit('                             medianEstimatedShiftPx=np.median(shifts,axis=0).tolist())',
        '''                             medianEstimatedShiftPx=np.median(shifts,axis=0).tolist())
                if name=="shiftAndCurvature":
                    stats["sectorShiftErrorP95Px"]=by_sector(distance)''')
    start=base.index('    background=settings["background"]')
    end=base.index('    designs=',start)
    base=base[:start]+'''    cx=np.asarray([s[0] for s in stars],dtype=float)
    cy=np.asarray([s[1] for s in stars],dtype=float)
    u_field=2*cx/(width-1)-1
    v_field=2*cy/(height-1)-1
    xx=cx[:,None,None]+x
    yy=cy[:,None,None]+y
    u_pixel=2*xx/(width-1)-1
    v_pixel=2*yy/(height-1)-1
    amp_a,amp_b=settings["backgroundAmplitudeDn"]
    period_a,period_b=settings["backgroundPeriodsPx"]
    pattern=amp_a*np.sin(2*np.pi*(xx+0.68*yy)/period_a+0.2)+amp_b*np.cos(2*np.pi*(0.43*xx-yy)/period_b+0.6)
    cells=settings["blocksPerAxis"]
    sector=np.minimum(cells-1,(cx/width*cells).astype(int))+cells*np.minimum(cells-1,(cy/height*cells).astype(int))
    occupancy=np.bincount(sector,minlength=cells*cells)
    def by_sector(error):
        return {str(i):float(np.percentile(error[sector==i],95)) for i,count in enumerate(occupancy) if count>=5}
''' + base[end:]
    start=base.index("    cases=[]")
    end=base.index("    return {",start)
    base=base[:start]+'''    def kernel_map(distance,method):
        t=np.abs(distance)
        if method=="bilinear":
            return np.maximum(0,1-t)
        if method!="cubicKeys":
            raise ValueError("Unexpected shift kernel")
        return np.where(t<1,1.5*t**3-2.5*t*t+1,np.where(t<2,-0.5*t**3+2.5*t*t-4*t+2,0))

    def affine(center,coeff,a,b):
        return center+coeff[0]*a+coeff[1]*b

    cases=[]
    for method in settings["kernels"]:
        for name in settings["scenarios"]:
            displaced=name in {"position_only","full"}
            changed_gain=name in {"offset_and_gain","full"}
            dx=affine(settings["xShiftCenterPx"],settings["xShiftField"],u_field,v_field) if displaced else np.zeros(len(stars))
            dy=affine(settings["yShiftCenterPx"],settings["yShiftField"],u_field,v_field) if displaced else np.zeros(len(stars))
            gain=affine(settings["gainCenter"],settings["gainField"],u_field,v_field) if changed_gain else np.zeros(len(stars))
            if displaced:
                map_x=affine(settings["xShiftCenterPx"],settings["xShiftField"],u_pixel,v_pixel)
                map_y=affine(settings["yShiftCenterPx"],settings["yShiftField"],u_pixel,v_pixel)
                changed=np.zeros_like(ref)
                for x0 in range(-2,3):
                    for y0 in range(-2,3):
                        changed+=kernel_map(map_x-x0,method)*kernel_map(map_y-y0,method)*sub(flux,x0,y0)
            else:
                changed=ref
            tested=(changed*(1+gain[:,None,None])+pattern) if changed_gain else changed
            report=model(tested,gain,dx,dy)
            if name=="identity" and any(row["p95AbsoluteGainErrorPp"]!=0 for row in report.values()):
                raise ValueError("Identity control differs")
            cases.append({"field":field,"kernel":method,"scenario":name,"trueShiftRangePx":
                          [float(np.min(dx)),float(np.max(dx)),float(np.min(dy)),float(np.max(dy))],
                          "trueGainRangePercent":[float(100*np.min(gain)),float(100*np.max(gain))],
                          "scores":report})
''' + base[end:]
    edit('"basisCondition":conditions,"cases":cases}', '"basisCondition":conditions,"cases":cases,"sectorOccupancy":occupancy.tolist()}')
    return base


def main():
    sys.path.insert(0,str(DEPS))
    import numpy as np
    from astropy.io import fits
    reader_path=STORE/"BKL046-MARS-ZTF-oracolo-fondo-guadagno-20261203/verifica.py"
    score_path=STORE/"BKL046-MARS-ZTF-oracolo-registrazione-20261203/verifica.py"
    reader_sha="f9994bb256278b9780ecab157c69deac0377c107884d4a4b37a657f3582516da"
    registration_sha="ed5f0a899dcffbd82045ff04aa5417b5f74821cb1b86a4eb45bf68a61c11b0b1"
    reader={"__name__":"verified_readers"}
    method={"__name__":"verified_fixed_oracle"}
    score={"__name__":"fixed_basis_new_injector"}
    exec(compile(read(reader_path,reader_sha),str(reader_path),"exec"),reader)
    exec(compile(transform(read(score_path,registration_sha).decode()),str(score_path),"exec"),score)
    archive=LOCAL/"BKL046-MARS-ZTF-oracolo-paired-v1"
    pins=LOCAL/"BKL046-MARS-ZTF-coppia-continua-v1/acquisizione.json"
    anchor_raw=read(archive/"riscontro.json",reader["ANCHORS"])
    inputs=json.loads(read(pins,reader["ACQUISITION"]))
    exec(compile(read(archive/"misura.py",reader["METH"]),"verified-patches","exec"),method)
    anchors=json.loads(anchor_raw)["results"]
    results={}
    for field in EXPERIMENT["fields"]:
        source=STORE/"BKL046-MARS-ZTF-coppia-continua-v1-input"
        science=reader["pixels"](source/f"{field}-sci.fits",inputs[field]["science"],fits)
        dq=reader["pixels"](source/f"{field}-dq.fits",inputs[field]["mask"],fits)
        points=[tuple(p) for p in anchors[field]["anchorPositions"]]
        results[field]=score["score"](field,science,dq,points,EXPERIMENT,method["patches"],np)
    OUT.mkdir()
    protocol=write(OUT/"protocollo.json",EXPERIMENT)
    result=dict(fields=results,protocolSha256=protocol,anchorSha256=sha(anchor_raw),
                solverAndSupportFromArchivedOracle=True,backgroundGradientAndShearInjected=True,
                wcsEdited=False,nativeExecutions=0,scientificClosures=0)
    write(OUT/"riscontro.json",result)

if __name__=="__main__":
    main()
