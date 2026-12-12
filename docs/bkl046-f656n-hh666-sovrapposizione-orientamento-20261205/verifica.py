"""Project two-chip public HH666 measurements into hypothetical TR16 footprints."""
import hashlib
import json
from pathlib import Path
import runpy
import sys

ROOT=Path(__file__).parent.parent
PRIOR=ROOT/"BKL046-F656N-HH666-lato-pubblico-20261205"
ROLL=ROOT/"BKL046-F656N-TR16-sovrapposizione-orientamento-20261205/verifica.py"
ROLL_PIN="a945331ea4cdef1e8007c36053cccbd56526099aa5bb79874dd9368c22facb30"
FILES={
    1:("verifica-UVIS1.py","3627f229e9c0c0305d27d5d826fdc5c30a2e6e5f2d3b2bfbd5c5a17d920a0add",
       "riscontro-UVIS1.json","fd8fb34e81fbd1d295d0bdac91cf86d70a8fe56f4ae835bcbbd2446141135336"),
    2:("verifica.py","a763a387ae77e22732711d0ec95c0f664e7015c9a7694d5207cb72b6a9e8685a",
       "riscontro.json","c978098bd91475358393cf19b10aab305726f94737890fdc12b262e098a6e6b6"),
}


def read(path,pin):
    data=path.read_bytes()
    if hashlib.sha256(data).hexdigest()!=pin:
        raise ValueError(f"Pin differs: {path.name}")
    return data


def main():
    runtime,scipy,output=map(Path,sys.argv[1:])
    sys.path[:0]=[str(runtime),str(scipy)]
    import numpy as np
    from astropy.coordinates import SkyCoord,SkyOffsetFrame
    from astropy.time import Time
    import astropy.units as u
    read(ROLL,ROLL_PIN)
    envelopes=runpy.run_path(str(ROLL))["envelopes"]
    raw=read(ROOT/"BKL046-F656N-MAST-PSF-censimento-20261205/risposta.json",
             "f1052170fe1b68905dd13cb68b6270c1ab36672203784d5a4c492ef933bbc81a")
    target,=[r for r in json.loads(raw)["results"] if r["sci_data_set_name"]=="IFAG05030"]
    center=SkyCoord(target["sci_ra"]*u.deg,target["sci_dec"]*u.deg,frame="icrs")
    offset=SkyOffsetFrame(origin=center)
    epoch=Time(target["sci_start_time"],format="isot",scale="utc").jyear-2016
    support={}
    def collect(key,keep,ids,tracks):
        select=np.array([sid in keep for sid in ids])
        ra,dec,pma,pmd,_,_=tracks[select].T
        coords=SkyCoord((ra+pma*epoch/(3_600_000*np.cos(np.deg2rad(dec))))*u.deg,
                        (dec+pmd*epoch/3_600_000)*u.deg,frame="icrs").transform_to(offset)
        support[key,chip]=([sid for sid in ids if sid in keep],
                           np.column_stack((coords.lon.to(u.arcsec).value,coords.lat.to(u.arcsec).value)))
    for chip,(file_name,code,report_name,report_pin) in FILES.items():
        source=PRIOR/file_name
        baseline=json.loads(read(PRIOR/report_name,report_pin))
        def check_original(report):
            if json.loads(json.dumps(report))!=baseline:
                raise ValueError(f"Public photometric baseline differs on UVIS{chip}")
        text=read(source,code).decode()
        anchor='        counts=Counter(p["split"](value["xy"]) for value in keep.values())'
        if text.count(anchor)!=1:
            raise ValueError("Frozen instrumentation anchor differs")
        text=text.replace(anchor,'        collect(key,keep,ids,tracks)\n'+anchor)
        end=text.index('    with output.open("x"')
        tail=text.index('\n\n\nif __name__',end)
        text=text[:end]+"    check_original(report)\n"+text[tail:]
        env=dict(__name__="hh666_orientation_screen",__file__=str(source),collect=collect,check_original=check_original)
        old=sys.argv
        try:
            sys.argv=[str(source),str(runtime),str(scipy),str(output)]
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
    report=dict(schema="BKL046_HH666_TR16_ORIENTATION_ENVELOPE_PUBLIC_SOURCE_SCREEN_V1",
                publicPhotometryReproduced={k:v[3] for k,v in FILES.items()},
                targetDataset="IFAG05030",assumedCentreDeg=[center.ra.deg,center.dec.deg],
                nominalSideArcsec=162,nominalInteriorDegrees=86.1,rollSamplingDegrees=.25,
                extraMarginAlongRhombusAxesArcsec=[0,5,10],results=result,
                futureWcsVerified=False,futureChipAndDqVerified=False,scientificClosures=0)
    with output.open("x",encoding="utf-8",newline="\n") as f:
        json.dump(report,f,indent=2,sort_keys=True)
        f.write("\n")


if __name__=="__main__":
    main()
