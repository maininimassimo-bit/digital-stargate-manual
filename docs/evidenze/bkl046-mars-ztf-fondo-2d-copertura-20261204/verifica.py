from hashlib import sha256
import json
from pathlib import Path
import sys

STORE, LOCAL, DEPS, OUT = map(Path, sys.argv[1:])
OLDER = "BKL046-MARS-ZTF-oracolo-fasi-lattice-20261203"
OLDER_PIN = "af9847656bac3272ab1ba37bd15d2ecdf59dc874adf220470a43cf8bd0d853bc"
PROTOCOL = dict(fields=["Orion","M20"], boxes=[17,33,65], stride=64,
    offsets=[0,16,32,48], angles=[45,135], periods=[64,128,512],
    wavesAmplitudeDn=64, phasesDeg=[15,105], gaussianSigmaPx=[96,192], gaussianAmplitudeDn=96,
    minimumSupport=0.8, sectorsPerAxis=4, minimumSamplesPerSector=8,
    nativeThresholdsApproved=False)


def sha(raw):
    return sha256(raw).hexdigest()


def write(path,value):
    raw=(json.dumps(value,indent=2,sort_keys=True,allow_nan=False)+"\n").encode()
    with path.open("xb") as stream:
        stream.write(raw)
    return sha(raw)


def prepare_geometries(mask,np):
    height,width=mask.shape
    stride=PROTOCOL["stride"]
    safe=max(PROTOCOL["boxes"])//2
    indices=[]
    for dx in PROTOCOL["offsets"]:
        for dy in PROTOCOL["offsets"]:
            y,x=np.meshgrid(np.arange(stride//2+dy,height-safe,stride),
                            np.arange(stride//2+dx,width-safe,stride),indexing="ij")
            sector=(y.ravel()*4//height)*4+x.ravel()*4//width
            indices.extend((int(py),int(px),int(block),dx,dy) for py,px,block in
                           zip(y.ravel(),x.ravel(),sector,strict=True))
    points=np.array(indices)
    views={}
    for box in PROTOCOL["boxes"]:
        windows=np.lib.stride_tricks.sliding_window_view(mask,(box,box))
        radius=box//2
        eligible=np.zeros(len(points),dtype=bool)
        for start in range(0,len(points),192):
            section=points[start:start+192]
            good=windows[section[:,0]-radius,section[:,1]-radius]
            eligible[start:start+len(section)]=good.sum(axis=(1,2))>=PROTOCOL["minimumSupport"]*box**2
        views[box]=(windows,points[eligible])
    return views


def measure(values,mask,geometries,np):
    def span(data):
        return float(np.diff(np.percentile(data,[5,95]))[0])

    full=values[mask]
    reference=dict(spanDn=span(full),absoluteP99Dn=float(np.percentile(abs(full),99)))
    sectors=PROTOCOL["sectorsPerAxis"]
    pieces={}
    height,width=mask.shape
    sector_truth={}
    for sector in range(sectors*sectors):
        hy,wx=divmod(sector,sectors)
        y1=(hy*height+sectors-1)//sectors
        y2=((hy+1)*height+sectors-1)//sectors
        x1=(wx*width+sectors-1)//sectors
        x2=((wx+1)*width+sectors-1)//sectors
        local=values[y1:y2,x1:x2][mask[y1:y2,x1:x2]]
        sector_truth[sector]=float(np.percentile(abs(local),99)) if len(local) else None
    for box,(windows,points) in geometries.items():
        radius=box//2
        patch=np.lib.stride_tricks.sliding_window_view(values,(box,box))
        measured=np.zeros(len(points))
        for start in range(0,len(points),192):
            chunk=points[start:start+192]
            yy,xx=chunk[:,0]-radius,chunk[:,1]-radius
            eligible=windows[yy,xx]
            stamps=patch[yy,xx]
            measured[start:start+len(chunk)]=np.nanmedian(np.where(eligible,stamps,np.nan),axis=(1,2))
        center=values[points[:,0],points[:,1]]
        options={
            "onePhase":(points[:,3]==0)&(points[:,4]==0),
            "fourXPhases":points[:,4]==0,
            "sixteenXYPhases":np.ones(len(points),dtype=bool),
        }
        groups={}
        for name,eligible in options.items():
            pooled_span=span(measured[eligible])
            center_span=span(center[eligible])
            ratios={}
            for sector in range(sectors*sectors):
                rows=eligible&(points[:,2]==sector)
                if rows.sum()<PROTOCOL["minimumSamplesPerSector"]:
                    continue
                # P99 of absolute local effect. A tiny denominator is left unscaled.
                truth=sector_truth[sector]
                if truth is None:
                    raise ValueError("A populated sector lacks common truth support")
                value=float(np.percentile(abs(measured[rows]),99))
                ratios[str(sector)]=dict(samples=int(rows.sum()),measuredAbsoluteP99Dn=value,
                    truthAbsoluteP99Dn=truth,ratio=value/truth if truth>=1 else None)
            groups[name]=dict(samples=int(eligible.sum()),eligibleSectors=len(ratios),
                measurementSpanDn=pooled_span,centerSampleSpanDn=center_span,
                measurementSpanFraction=pooled_span/reference["spanDn"] if reference["spanDn"]>=1 else None,
                centerSampleSpanFraction=center_span/reference["spanDn"] if reference["spanDn"]>=1 else None,
                measuredAbsoluteP99Dn=float(np.percentile(abs(measured[eligible]),99)),
                sectors=ratios)
        pieces[str(box)]=groups
    return dict(reference=reference,boxes=pieces)


def main():
    sys.path.insert(0,str(DEPS))
    import numpy as np
    from astropy.io import fits
    reader=STORE/OLDER/"verifica.py"
    source=reader.read_bytes()
    if sha(source)!=OLDER_PIN:
        raise ValueError("Pinned read helper differs")
    symbols={"__name__":"archived_background_reader"}
    exec(compile(source,str(reader),"exec"),symbols)
    acquisition=LOCAL/"BKL046-MARS-ZTF-coppia-continua-v1/acquisizione.json"
    records=json.loads(symbols["checked"](acquisition,symbols["ACQUISITION_PIN"]))
    data={}
    for field in PROTOCOL["fields"]:
        selected=STORE/"BKL046-MARS-ZTF-coppia-continua-v1-input"
        ref=symbols["image"](selected/f"{field}-sci.fits",records[field]["science"],fits).astype(np.float64)
        dq=symbols["image"](selected/f"{field}-dq.fits",records[field]["mask"],fits)
        support=np.isfinite(ref)&(dq==0)
        yy,xx=np.ogrid[:ref.shape[0],:ref.shape[1]]
        geometries=prepare_geometries(support,np)
        def run_case(signal,kind,**parameters):
            observed=(ref+signal)-ref
            error=np.max(abs(observed[support]-signal[support]))
            if error>1e-8:
                raise ValueError("Injected scene differs after observation")
            return dict(kind=kind,parameters=parameters,maxArithmeticErrorDn=float(error),
                        **measure(observed,support,geometries,np))
        cases=[]
        for angle in PROTOCOL["angles"]:
            theta=np.deg2rad(angle)
            axis=xx*np.cos(theta)+yy*np.sin(theta)
            for period in PROTOCOL["periods"]:
                for phase in PROTOCOL["phasesDeg"]:
                    signal=PROTOCOL["wavesAmplitudeDn"]*np.sin(2*np.pi*axis/period+np.deg2rad(phase))
                    cases.append(run_case(signal,"diagonalWave",angleDeg=angle,periodPx=period,phaseDeg=phase))
        for sigma in PROTOCOL["gaussianSigmaPx"]:
            center_x=int(0.28*ref.shape[1])
            center_y=int(0.32*ref.shape[0])
            signal=PROTOCOL["gaussianAmplitudeDn"]*np.exp(-((xx-center_x)**2+(yy-center_y)**2)/(2*sigma**2))
            cases.append(run_case(signal,"localizedPositive",sigmaPx=sigma,centerX=center_x,centerY=center_y))
        null=run_case(np.zeros_like(ref),"identity")
        if any(group["measurementSpanDn"]!=0 for box in null["boxes"].values() for group in box.values()):
            raise ValueError("Identity reported a background effect")
        data[field]=dict(eligiblePixels=int(support.sum()),shape=list(ref.shape),cases=[*cases,null])
    OUT.mkdir()
    pin=write(OUT/"protocollo.json",PROTOCOL)
    write(OUT/"riscontro.json",dict(fields=data,protocolSha256=pin,realScienceAndDQ=True,
        phaseWindowsCanOverlap=True,nativeExecutions=0,admissionRequested=False,scientificClosures=0))

if __name__=="__main__":
    main()
