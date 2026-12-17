from hashlib import sha256
import json
from pathlib import Path
import sys


PIN={
    "program":"ed303b9c005d07928b290d351613d344b37c7cb6f07b37c4a5ef3a29ba5d3e6e",
    "baseline":"829812223d0e6076ec419f77c425574ae54436fd4cb76440162845ac15699ab9",
    "spectra":"bdf8a4418e4f53bfba2c54035d7619585f83875317e179fee55f85812d6a8560",
    "optical":"f74d3f6dbfe4e23a6a0dc6211a91b2e0e2de1733b3a6f4bde764fe571795d372",
    "siril":"a0ffded89e6e3aea6931fc1faa2a792edd561e49919fa9f64e1060449380a11e",
    "prior":"a7f6cf854bd974f6eda3f37efbb3908897f1fdae394b52cab12273452aaeca08",
}
CONFIGS={"IC1805":("stockCanon400to720",),"M8M20":("pixSony_UVIR_LPro","sirilIMX571_LPro")}


def read(path,key):
    raw=Path(path).read_bytes()
    if sha256(raw).hexdigest()!=PIN[key]:
        raise ValueError(f"Frozen source differs: {Path(path).name}")
    return raw


def main():
    directory,physical,packages,optical=map(Path,sys.argv[1:])
    folder=physical/"BKL046-Bayer-passband-v1"
    xp=physical/"BKL046-Bayer-XP-GAVO-v1"
    source=folder/"prove.py"
    files={"spectra":xp/"gavo-xp.vot","optical":optical,"siril":folder/"imx571-siril.json","prior":xp/"riscontro.json"}
    for key,path in files.items():
        read(path,key)
    baseline=json.loads(read(folder/"riscontro-verificato.json","baseline"))
    text,token,_=read(source,"program").decode("utf-8-sig").partition('with args.output.open("x"')
    if not token:
        raise ValueError("Frozen write boundary differs")
    cli=[str(source),"--runtime",str(packages),"--output",str(directory/"unused.json")]
    for key,path in files.items():
        cli.extend((f"--{key}",str(path)))
    saved=sys.argv
    scope={"__file__":str(source)}
    try:
        sys.argv=cli
        exec(compile(text,str(source),"exec"),scope)
    finally:
        sys.argv=saved
    if json.loads(json.dumps(scope["result"]))!=baseline:
        raise ValueError("Baseline optical comparison differs")

    np=scope["np"]
    table=scope["vt"].to_table()
    uncertainties={str(row["source_id"]):np.asarray(row["flux_error"],dtype=float) for row in table}
    wave=scope["wave"]
    per_field={}
    constant=2.5/np.log(10.)
    for field,names in CONFIGS.items():
        records=scope["prior"][field]["rows"]
        fit=np.asarray([r["fit"] for r in records],dtype=bool)
        test=~fit
        observed=np.asarray([r["instrumentalBminusR6"] for r in records],dtype=float)
        models={}
        for name in names:
            grid,band_response=scope["responses"][field][name]
            idx=np.searchsorted(wave,grid)
            f=np.asarray([scope["spectra"][r["sourceId"]][idx] for r in records])
            sigma=np.asarray([uncertainties[r["sourceId"]][idx] for r in records])
            if not np.isfinite(sigma).all() or (sigma<0).any():
                raise ValueError("Invalid spectra uncertainty")
            dx=np.diff(grid)
            trap=np.r_[dx[0]/2,(dx[:-1]+dx[1:])/2,dx[-1]/2]
            kernel=trap[None,:]*np.asarray(band_response)
            bands=f@kernel.T
            predicted=-2.5*np.log10(bands[:,0]/bands[:,1])
            frozen=np.asarray([r["colors"][name] for r in baseline["fields"][field]["perStar"]])
            np.testing.assert_allclose(predicted,frozen,atol=2e-14)
            jac=constant*(kernel[1][None,:]/bands[:,1,None]-kernel[0][None,:]/bands[:,0,None])
            weighted=jac*sigma
            diagonal=np.sqrt(np.sum(weighted**2,axis=1))
            same_sign=abs(np.sum(weighted,axis=1))
            upper=np.sum(abs(weighted),axis=1)
            if (diagonal>upper+1e-15).any() or (same_sign>upper+1e-15).any():
                raise ValueError("Covariance bound control fails")
            ratio=abs(sigma)@abs(kernel).T/bands
            # Explicitly test the nonlinear color response to the rank-one maximizer directions.
            displacement=np.sign(jac)*sigma
            stress=[]
            for sign in (-1,1):
                changed=(f+sign*displacement)@kernel.T
                if (changed<=0).any():
                    raise ValueError("Sign-aligned perturbation invalidates the color log")
                magnitude=-2.5*np.log10(changed[:,0]/changed[:,1])
                stress.append(abs(magnitude-predicted))
            stress_change=np.max(stress,axis=0)
            method_rows={}
            for i,method in enumerate(("drop1","drop07","bilinearByParity")):
                zero=np.median(observed[fit,i,0]-predicted[fit])
                errors=abs(observed[test,i]-(predicted[test]+zero)[:,None])
                method_rows[method]=dict(p90AbsoluteObservedResidual=np.quantile(errors,.9,axis=0).tolist(),
                    countResidualAboveThreeTimesPerSourceLinearUpperBound=(errors>3*upper[test,None]).sum(axis=0).tolist())
            def p90(v):
                return float(np.quantile(v[test],.9))
            models[name]=dict(testStars=int(test.sum()),medianUpperBound=float(np.median(upper[test])),
                p90DiagonalSigmaMag=p90(diagonal),p90SameSignCovarianceSigmaMag=p90(same_sign),
                p90AnyCovarianceUpperSigmaMag=p90(upper),p90FinitePerturbationColorChangeMag=p90(stress_change),
                maximumSingleBandPerturbationFraction=float(np.max(ratio[test])),
                maximumNonlinearMinusLinearStressMag=float(np.max(abs(stress_change[test]-upper[test]))),
                methods=method_rows)
        per_field[field]=models
    result=dict(schema="BKL046_GAIA_XP_BAYER_COLOR_COVARIANCE_ENVELOPE_V1",
                inputPins=PIN,opticalComparisonExactlyReplayed=True,heldOutStarsOnly=True,
                usesMarginalErrorsAndLinearPropagation=True,actualWavelengthCovarianceAvailable=False,
                calibrationZeroHeldFixed=True,fields=per_field,nativeExecutions=0,scientificClosures=0)
    with (directory/"riscontro.json").open("x",encoding="utf-8",newline="\n") as out:
        json.dump(result,out,indent=2,allow_nan=False)
        out.write("\n")


if __name__=="__main__":
    main()

