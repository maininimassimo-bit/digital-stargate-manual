"""Project measured public UVIS sources into hypothetical full-frame TR16 footprints."""
import hashlib
import json
from pathlib import Path
import sys

ROOT=Path(__file__).parent.parent
PRIOR=ROOT/"BKL046-F656N-TR16-coppia-91arcsec-20261205"
CODE="3e4edfacba31dfc552df5078df6df0bce57f6eb845f2e75169e386d8adb98cf0"
BASE="ce6d957d19231526216d60c1b871511d6d8af0e007532b462f2c107c9cfa8c32"
CAT="f1052170fe1b68905dd13cb68b6270c1ab36672203784d5a4c492ef933bbc81a"
INPUT="51bbdbc071caf245d07ee9a040c6205f2467fceb0fb3f7454d1c8867b986079e"


def read(path, pin):
    raw=path.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=pin:
        raise ValueError(f"Pin differs: {path.name}")
    return raw


def envelopes(np, points):
    if not len(points):
        raise ValueError("No public profile sources")
    east,north=points.T
    angles=np.deg2rad(np.arange(0,360,.25))
    xc=east[None]*np.cos(angles[:,None])+north[None]*np.sin(angles[:,None])
    yc=-east[None]*np.sin(angles[:,None])+north[None]*np.cos(angles[:,None])
    theta=np.deg2rad(86.1)
    v=yc/np.sin(theta)
    u=xc-v*np.cos(theta)
    answers={}
    for padding in (0,5,10):
        half=81+padding
        count=((abs(u)<=half)&(abs(v)<=half)).sum(axis=1)
        radius=2*half*np.cos(theta/2)
        answers[str(padding)]={"min":int(count.min()),"max":int(count.max()),
                               "withinCircumscribedRadius":int((np.hypot(east,north)<=radius).sum()),
                               "anglesAtLeast60":int((count>=60).sum())}
    return answers


def main():
    runtime,scipy,output=map(Path,sys.argv[1:])
    sys.path[:0]=[str(runtime),str(scipy)]
    import numpy as np
    from astropy.coordinates import SkyCoord, SkyOffsetFrame
    from astropy.time import Time
    import astropy.units as u
    source=PRIOR/"verifica.py"
    baseline=json.loads(read(PRIOR/"riscontro.json",BASE))
    raw=read(ROOT/"BKL046-F656N-MAST-PSF-censimento-20261205/risposta.json",CAT)
    target,=[r for r in json.loads(raw)["results"] if r["sci_data_set_name"]=="IFAG05030"]
    center=SkyCoord(target["sci_ra"]*u.deg,target["sci_dec"]*u.deg,frame="icrs")
    offset=SkyOffsetFrame(origin=center)
    epoch=Time(target["sci_start_time"],format="isot",scale="utc").jyear-2016
    support={}
    def collect(key,chip,keep,ids,tracks):
        select=np.array([sid in keep for sid in ids])
        ra,dec,pma,pmd,_,_=tracks[select].T
        coords=SkyCoord((ra+pma*epoch/(3_600_000*np.cos(np.deg2rad(dec))))*u.deg,
                        (dec+pmd*epoch/3_600_000)*u.deg,frame="icrs").transform_to(offset)
        support[key,chip]=([sid for sid in ids if sid in keep],
                           np.column_stack((coords.lon.to(u.arcsec).value,coords.lat.to(u.arcsec).value)))
    text=read(source,CODE).decode()
    anchor='        counts=Counter(p["split"](value["xy"]) for value in keep.values())'
    if text.count(anchor)!=1:
        raise ValueError("Frozen instrumentation anchor differs")
    text=text.replace(anchor,'        collect(key,chip,keep,ids,tracks)\n'+anchor)
    end=text.index('    with output.open("x"')
    tail=text.index('\n\n\nif __name__',end)
    text=text[:end]+"    check_original(report)\n"+text[tail:]
    def check_original(report):
        if json.loads(json.dumps(report))!=baseline:
            raise ValueError("Public photometric baseline differs")
    env=dict(__name__="tr16_orientation_screen",__file__=str(source),collect=collect,check_original=check_original)
    old=sys.argv
    try:
        sys.argv=[str(source),str(runtime),str(scipy),str(output),INPUT]
        exec(compile(text,str(source),"exec"),env)
        env["main"]()
    finally:
        sys.argv=old
    result={}
    for key in sorted({k for k,_ in support}):
        ids1,p1=support[key,1]
        ids2,p2=support[key,2]
        if set(ids1)&set(ids2):
            raise ValueError("Source assigned to both public chips")
        samples=np.vstack((p1,p2))
        result[key]=dict(publicStamps=len(samples),nominalRhombusAndPaddedScenarios=envelopes(np,samples))
    report=dict(schema="BKL046_TR16_ORIENTATION_ENVELOPE_PUBLIC_SOURCE_SCREEN_V1",
                publicPhotometryReproduced=BASE,targetDataset="IFAG05030",assumedCentreDeg=[center.ra.deg,center.dec.deg],
                nominalSideArcsec=162,nominalInteriorDegrees=86.1,rollSamplingDegrees=.25,
                extraMarginAlongRhombusAxesArcsec=[0,5,10],results=result,
                futureWcsVerified=False,futureChipAndDqVerified=False,scientificClosures=0)
    with output.open("x", encoding="utf-8",newline="\n") as f:
        json.dump(report,f,indent=2,sort_keys=True)
        f.write("\n")


if __name__=="__main__":
    main()
