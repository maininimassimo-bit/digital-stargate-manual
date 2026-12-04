"""Exercise the frozen GO-9433 peak detector with faint synthetic companions."""
from hashlib import sha256
import json
from pathlib import Path
import sys


HERE=Path(__file__).resolve().parent
BASE=HERE.parent
SOURCE=BASE/"BKL046-GO9433-controlli-senza-compagno-20261204"
PINS={"verifica.py":"a197f3756ed085ab27f30bc91b2f9229e9a3d918da8ad9fa1dff2bd6aa589f2d",
      "riscontro-intervisita.json":"5b6579ea526fbe99085a9f0738ee7c0c69b9ee20844349390b7d3c48e9180f80"}
MODEL="6a8d9af2f12d7961686a58c95584faea0132f277eee5592a87412577eca8a892"
RECIPE="1e3c0ce1d9bc89800f4f249c49d34a1b8852e34fad9f377804eb9b26d4ec978c"
TEST_RATES=(2.4,6.,18.,40.)
TEST_SEPARATIONS=(4,7,9)


def read(path,pin):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=pin:
        raise ValueError(f"Pin differs: {path.name}")
    return raw


def replace(text,old,new):
    if text.count(old)!=1:
        raise ValueError("Frozen detector anchor changed")
    return text.replace(old,new)


def main():
    report,scratch=map(Path,sys.argv[1:])
    if scratch.drive!="O:" or scratch.exists():
        raise ValueError("Scratch must be a new file on O:")
    source=read(SOURCE/"verifica.py",PINS["verifica.py"]).decode()
    source=replace(source,"    measured=[]",'''    import io
    import runpy
    from astropy.io import fits
    recipe=BASE/"DSG-Shared-BKL046-GO14949-ePSF-6f208aaeadf3"/"compare_epsf.py"
    model=BASE/"DSG-Shared-BKL046-NGC6341-ePSF-05c71a37d6ea"/"STDPSF_ACSWFC_F606W_SM3.fits"
    read(recipe,RECIPE)
    epsf=runpy.run_path(str(recipe))
    grid=fits.getdata(io.BytesIO(read(model,MODEL))).astype(float)
    if grid.shape!=(90,101,101):
        raise ValueError("Unexpected ePSF dimensions")
    trials=defaultdict(Counter)
    tested_sources=defaultdict(set)

    def simulate(sci,dq,err,pos,chip,original,index):
        cut,flags,sigma=(engine["stamp"](plane,pos) for plane in (sci,dq,err))
        if cut is None:
            return
        origin=np.rint(pos)
        x=origin[0]+engine["xx"]; y=origin[1]+engine["yy"]
        group="fullWell" if original[2]&256 else "noCentralFlag" if original[2]==0 else "otherCentralFlag"
        baseline=[np.asarray(peak["offsetPixels"]) for peak in original[0]]
        for separation in TEST_SEPARATIONS:
            for delta in ((separation,0),(-separation,0),(0,separation),(0,-separation)):
                target=pos+np.asarray(delta)
                expected=target-origin
                dx=x-target[0]; dy=y-target[1]
                inside=(dx>=-12.5)&(dx<12.5)&(dy>=-12.5)&(dy<12.5)
                profile=np.zeros(x.shape)
                profile[inside]=epsf["sample"](np,epsf["psf_at"](np,grid,target,chip),dx[inside],dy[inside])
                pam=engine["pams"][chip][round(target[1]),round(target[0])]
                if not np.isfinite(pam) or pam<=0:
                    raise ValueError("Invalid pixel area factor")
                for rate in TEST_RATES:
                    key=(group,separation,rate)
                    entry=trials[key]
                    if any(np.linalg.norm(offset-expected)<=1 for offset in baseline):
                        entry["preExistingPeak"]+=1
                        continue
                    modified=cut+profile*(340*rate/pam)
                    sky=engine["sky"](modified,flags)
                    if sky is None:
                        entry["backgroundInvalid"]+=1
                        continue
                    detected=engine["local_neighbours"](modified,flags,sigma,disk,sky)
                    selected=[peak for peak in detected if peak["dq"]==0 and
                              peak["relativeCoreFlux"]>=protocol["minimumRelativeCompanionFlux"]]
                    entry["injected"]+=1
                    entry["recoveredWithinPixel"]+=0
                    tested_sources[key].add(index)
                    if any(np.linalg.norm(np.asarray(peak["offsetPixels"])-expected)<=1 for peak in selected):
                        entry["recoveredWithinPixel"]+=1

    measured=[]''')
    source=replace(source,"                    peaks,_,flag=data","""                    simulate(sci,dq,err,pos,long[ext][3],data,index)
                    peaks,_,flag=data""")
    source=replace(source,'                isolatedTruthQualified=False,falseSplitRateQualified=False,nativeExecutions=0,scientificClosures=0)',
                   '''                isolatedTruthQualified=False,falseSplitRateQualified=False,nativeExecutions=0,scientificClosures=0,
                injectionResults=[dict(centralDq=group,separationPixels=sep,injectedElectronsPerSecond=rate,
                                       distinctStarOrdinals=len(tested_sources[(group,sep,rate)]),**counts)
                                  for (group,sep,rate),counts in sorted(trials.items())])''')
    namespace=dict(__file__=str(SOURCE/"verifica.py"),__name__="injection_study",read=read,MODEL=MODEL,
                   RECIPE=RECIPE,TEST_RATES=TEST_RATES,TEST_SEPARATIONS=TEST_SEPARATIONS)
    exec(compile(source,namespace["__file__"],"exec"),namespace)
    original=sys.argv
    try:
        sys.argv=[original[0],str(scratch)]
        fit=namespace["main"]
        fit()
        records=json.loads(scratch.read_bytes())
    finally:
        sys.argv=original
        scratch.unlink(missing_ok=True)
    injections=records.pop("injectionResults")
    reference=json.loads(read(SOURCE/"riscontro-intervisita.json",PINS["riscontro-intervisita.json"]))
    if records!=reference:
        raise ValueError("Original preinjection detection has changed")
    result=dict(schema="BKL046_GO9433_FROZEN_PEAK_DETECTOR_SIGNAL_INJECTION_V1",pins=PINS,
                sameOriginalControlsAndPeaks=True,injections=injections,
                fixedScienceQualityAndErrorPlanes=True,injectedShotNoiseRealized=False,
                perStarFalseSplitRateQualified=False,nativeExecutions=0,scientificClosures=0)
    with report.open("x",encoding="utf-8") as file:
        json.dump(result,file,indent=2,sort_keys=True,allow_nan=False)
        file.write("\n")
    print(json.dumps(injections))


if __name__=="__main__":
    main()
