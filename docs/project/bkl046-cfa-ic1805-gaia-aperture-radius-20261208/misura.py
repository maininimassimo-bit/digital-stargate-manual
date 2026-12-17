"""Check aperture-radius sensitivity on real Canon CFA Gaia correction replays."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys


def exact(path, digest):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=digest:
        raise ValueError(f"SOURCE_PIN: {path.name}")
    return raw


def main(base, physical, packages, dll, output):
    root=Path(__file__).parent
    plan=json.loads(exact(root/"protocollo.json","86e9a6a48730844edbfa9d972d25d854684b198fe1fed78ffdcc4f81bad92bca"))
    script=base/"trasferisci.py"
    source=exact(script,plan["driverSha256"]).decode()
    expected=json.loads(exact(base/"riscontro.json",plan["reportSha256"]))
    matrices={}

    def capture(ops,key,cal,channel,packed,common):
        np=ops["np"]
        masks={r:ops["R2"]<=r*r for r in plan["radiiNativePixels"]}
        assert np.array_equal(masks[6],ops["AP"])
        low,high=plan["backgroundAnnulusNativePixels"]
        annulus=(ops["R2"]>=low*low)&(ops["R2"]<high*high)
        assert np.array_equal(annulus,ops["RING"])
        rim=annulus&common
        support=plan["minimumSupport"]
        if rim.sum()<support*annulus.sum():
            return
        gx,gy=(ops[key] for key in ("GX","GY"))

        def design(take):
            return np.column_stack([np.ones(take.sum()),gx[take],gy[take]])

        prepared={}
        for combination,stack in packed.items():
            value=np.divide(stack[1],stack[0],out=np.zeros_like(stack[1]),where=stack[0]>1e-8)
            params,_,rank,_=np.linalg.lstsq(design(rim),value[rim],rcond=None)
            assert rank==3
            prepared[combination]=(value,params)
        for radius,mask in masks.items():
            core=mask&common
            if core.sum()<support*mask.sum():
                continue
            grid=design(core)
            flux={combo:float(np.sum(value[core]-grid@params)*ops["DX"]**2)
                  for combo,(value,params) in prepared.items()}
            matrices[key,cal,channel,radius]=(int(core.sum()),flux)

    hook="                values = {}"
    assert source.count(hook)==1
    scoped=dict(__name__="frozen_real_cfa_transfer",capture=capture)
    exec(compile(source.replace(hook,"                capture(ops,key,cal,channel,packed,common)\n"+hook),
                 str(script),"exec"),scoped)
    reference=scoped["run"](physical,packages,dll,root)
    assert reference==expected
    labels=scoped["LABELS"]
    ids=[row["ordinal"] for row in expected["rows"]]
    modes=("directCfa","debayerFirst")
    radii=plan["radiiNativePixels"]
    result={}
    rows=[]
    for row in expected["rows"]:
        key=row["ordinal"]
        for cal in "AB":
            for ch in "RGB":
                record=dict(star=key,calibration=cal,channel=ch,radii={})
                for radius in radii:
                    data=matrices.get((key,cal,ch,radius))
                    if data is None:
                        record["radii"][str(radius)]=dict(status="MISSING_SHARED_SUPPORT")
                        continue
                    pixels,flux=data
                    state="OK" if min(flux.values())>0 else "NONPOSITIVE_FLUX"
                    if radius==6:
                        expected_case=row["results"][cal][ch]
                        assert expected_case["state"]==("MEASURED" if state=="OK" else state)
                        for (label,half,mode),value in flux.items():
                            assert abs(expected_case["flux"][label][mode][half]-value)<2e-9
                    record["radii"][str(radius)]=dict(status=state,coreSamples=pixels,
                        flux={label:{m:[flux[label,h,m] for h in (0,1)] for m in modes} for label in labels})
                rows.append(record)

    import numpy as np
    for ch in "RGB":
        common_ids=[key for key in ids if all(
            (key,cal,ch,radius) in matrices and min(matrices[key,cal,ch,radius][1].values())>0
            for cal in "AB" for radius in radii)]
        analysis={}
        for radius in radii:
            steps=[]
            for cal in "AB":
                for label in labels:
                    p90={}
                    for mode in modes:
                        pairs=np.array([[matrices[key,cal,ch,radius][1][label,half,mode] for half in (0,1)]
                                        for key in common_ids])
                        p90[mode]=float(np.quantile(200*abs(pairs[:,0]-pairs[:,1])/pairs.sum(axis=1),.9))
                    steps.append(dict(calibration=cal,correction=label,p90=p90,
                                      debayerMinusDirectPp=p90["debayerFirst"]-p90["directCfa"]))
            analysis[str(radius)]=steps
        result[ch]=dict(commonStars=len(common_ids),stars=common_ids,outcomes=analysis,
                        supportByRadius={str(radius):dict(Counter(row["radii"][str(radius)]["status"]
                            for row in rows if row["calibration"]=="A" and row["channel"]==ch)) for radius in radii})
    report=dict(schema="BKL046_IC1805_GAIA_CFA_APERTURE_TRANSFER_V1",historicalReportExact=True,
                protocolSha256="86e9a6a48730844edbfa9d972d25d854684b198fe1fed78ffdcc4f81bad92bca",registeredStars=len(ids),summary=result,raw=rows,
                scientificClosures=0,nativeExecutions=0)
    with output.open("x",encoding="utf-8",newline="\n") as writer:
        json.dump(report,writer,sort_keys=True,allow_nan=False,indent=2)
        writer.write("\n")


if __name__=="__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))