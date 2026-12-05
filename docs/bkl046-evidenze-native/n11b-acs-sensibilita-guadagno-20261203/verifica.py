import hashlib
import itertools
import json
from pathlib import Path
import sys


def checked(path,pin):
    raw=path.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=pin:
        raise ValueError(f"Frozen source differs: {path.name}")
    return raw


def main():
    directory,runtime,support,archive=map(Path,sys.argv[1:])
    previous=archive/"BKL046-N11B-ACS-allineamento-visite-20261203"
    loader=previous/"verifica.py"
    source=checked(loader,"2d510ad05aaa905f7d8514fcba611fbd9292cc2b8953b082870a31b20684c4ea").decode()
    report=json.loads(checked(previous/"riscontro.json","aec162df9f89bf64df9e9dcc913a999721a7d48d022a98c950a5ce0932f73890"))
    images,middle=source.split("    def highpass(image,mask):",1)
    sky_field='    sky,clear=loaded["loaded"]["grids"]["N11B"]'
    _,sample=middle.split(sky_field,1)
    sample,_=sample.split("    rows=[]",1)
    line="        predictions[visit,use_shift]=(inverse@np.array(data))[2]*50."
    if sample.count(line)!=1:
        raise ValueError("Frozen sampling boundary differs")
    sample=sample.replace("    predictions={}","    predictions={}\n    per_band={}")
    sample=sample.replace(line,"        per_band[visit,use_shift]=np.array(data)\n"+line)
    code=(images+f"    shift=np.asarray({report['shiftReferencePixels']!r})\n"+sky_field+sample+"    return locals()\n")
    ns={"__file__":str(loader)}
    args=sys.argv
    try:
        sys.argv=[str(loader),str(directory),str(runtime),str(support),str(archive)]
        exec(compile(code,str(loader),"exec"),ns)
        data=ns["main"]()
    finally:
        sys.argv=args

    np=data["np"]
    coefficients=data["inverse"][2]*50
    bands=data["loaded"]["filters"]
    contributions=[data["per_band"][key]*coefficients[:,None] for key in (("01",False),("02",True))]
    rows=[]
    for expected in report["contrasts"]:
        radius=expected["radius"]
        on=data["common"]&(data["rad"]<=radius)
        off=data["common"]&data["ring"]
        def scores(first,second):
            return np.array([np.sum(gain[:,None]*values[:,on],axis=0).mean()-
                             np.median(np.sum(gain[:,None]*values[:,off],axis=0))
                             for values,gain in zip(contributions,(first,second),strict=True)])
        one=np.ones(len(bands))
        nominal=scores(one,one)
        np.testing.assert_allclose(nominal,expected["bilinearShifted"],rtol=1e-10,atol=0.)
        np.testing.assert_allclose(scores(1.02*one,1.02*one),1.02*nominal,rtol=1e-10,atol=0.)
        individual={}
        for i,band in enumerate(bands):
            delta=np.eye(len(bands))[i]*.01
            plus,minus=scores(one+delta,one-delta),scores(one-delta,one+delta)
            individual[band]=float(((plus[1]-plus[0])-(minus[1]-minus[0]))/2)
        variants=[]
        for percent in (.005,.01,.02):
            for mode in ("commonByBand","opposedBetweenVisits"):
                values=[]
                for factors in itertools.product((-1.,1.),repeat=len(bands)):
                    shift=percent*np.array(factors)
                    first,second=one+shift,one+shift if mode=="commonByBand" else one-shift
                    values.append(scores(first,second))
                values=np.stack(values)
                differences=values[:,1]-values[:,0]
                variants.append(dict(
                    fractionalAmplitude=percent,mode=mode,vertices=len(values),
                    pairedDifferenceRange=[float(differences.min()),float(differences.max())],
                    visitRanges=[values.min(axis=0).tolist(),values.max(axis=0).tolist()],
                    signPreserved=int(np.sum((np.sign(values)==np.sign(nominal)).all(axis=1))),
                ))
        rows.append(dict(radius=radius,baseline=nominal.tolist(),
                         pairedResponseToOnePercentOpposedByBand=individual,variants=variants))
    result=dict(schema="BKL046_N11B_ACS_RELATIVE_GAIN_SENSITIVITY_V1",
                assumedVelocityKmS=300,scenariosAreCalibrationEstimates=False,
                physicalFluxQualified=False,nativeExecutions=0,rows=rows)
    with (directory/"riscontro.json").open("x",encoding="utf-8",newline="\n") as out:
        json.dump(result,out,indent=2,allow_nan=False)
        out.write("\n")


if __name__=="__main__":
    main()
