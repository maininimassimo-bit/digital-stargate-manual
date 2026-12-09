"""Test the sensitivity of ACS ratios to a Gaussian spectral broadening model."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

local,h,output=map(Path,sys.argv[1:])
parent=local/"BKL046-GaiaXP-ACS-fotometria-standard-v1"
pins={
    "driver":"7f429019605c019c24cb8990b708866d7913497ce54505d97daac43b45f58890",
    "baseline":"d37b9f5e062e626ac33c550d82f52ce8ed1e4b7c3e65323d15c1e082d1dcd852",
}
powers=(22,40,55,78,100)
steps=(2.5e-5,1.25e-5)
bounds=(2400.,14000.)
measurements={}


def checked(path,key):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=pins[key]:
        raise ValueError(f"Pin differs: {key}")
    return raw


def broader(np,wave,reference,grid,step):
    lo,hi=np.log(bounds)
    if wave[0]>bounds[0] or wave[-1]<bounds[1]:
        raise ValueError("CALSPEC lacks convolution margin")
    logwave=lo+step*np.arange(int((hi-lo)/step)+1)
    wavelength=np.exp(logwave)
    density=np.interp(wavelength,wave,reference)*wavelength
    output={}
    for power in powers:
        sigma=1./(2*np.sqrt(2*np.log(2))*power*step)
        reach=int(np.ceil(7*sigma))
        if min(np.log(grid[0])-logwave[0],logwave[-1]-np.log(grid[-1]))<=reach*step:
            raise ValueError("Output grid too close to the convolution boundary")
        coords=np.arange(-reach,reach+1)
        kernel=np.exp(-.5*(coords/sigma)**2)
        kernel/=kernel.sum()
        np.testing.assert_allclose(kernel.sum(),1.,rtol=0,atol=5e-16)
        n_full=len(density)+len(kernel)-1
        n_fft=1 << (n_full-1).bit_length()
        fft=np.fft.rfft(density,n_fft)*np.fft.rfft(kernel,n_fft)
        convolved=np.fft.irfft(fft,n_fft)[:n_full]
        np.testing.assert_allclose(convolved.sum(),density.sum(),rtol=1e-12,atol=0.)
        cropped=convolved[reach:reach+len(density)]
        output[power]=np.interp(np.log(grid),logwave,cropped)/grid
    return output


def record_broadening(np,star,row,chain,wavelengths,ref,grid,plan,synthesize):
    if star not in measurements:
        measurements[star]={"spectra":[broader(np,wavelengths,ref,grid,s) for s in steps],"rows":[]}
    stored=measurements[star]
    tests={}
    for power in powers:
        flux=[spectra[power] for spectra in stored["spectra"]]
        values,_,_=synthesize(chain,grid,flux,plan)
        if min(values)<=0:
            raise ValueError("Nonpositive synthetic band rate")
        tests[power]=[float(v) for v in values]
    stored["rows"].append(dict(band=row["band"],mjd=row["startMjd"],rates=tests))


driver=parent/"verifica.py"
source=checked(driver,"driver").decode()
needle='        common, common_response, tail_grid = synthesize(chain, grid, [gaia, ref_grid, gaia_masked], plan)'
if source.count(needle)!=1:
    raise ValueError("Unexpected band synthesis boundary")
source=source.replace(needle,needle+'\n        record_broadening(np,star,row,chain,wavelengths,ref,grid,plan,synthesize)')
original=sys.argv
with TemporaryDirectory(dir=output.parent) as temp:
    replay=Path(temp)/"replay.json"
    try:
        sys.argv=[str(driver),*map(str,[
            parent/"protocollo.json",local/"BKL046-GaiaXP-standard-ACS-v1"/"spettri-locali.json",
            local/"BKL046-v571-varianza-filtri-acs-v1"/"protocol.json",
            local/"BKL046-ACS-10054-standard-replica-v1"/"riscontro.json",
            local/"BKL046-GD71-ACS-CALSPEC-storico-v1"/"riscontro.json",
            h/"BKL046-GaiaXPy-controlli-CALSPEC-v572"/"gd71_stiswfcnic_004.fits",
            local/"BKL046-GD153-ACS-fotometria-tre-bande-v1"/"misura-riscontro.json",
            local/"BKL046-GD153-ACS-CALSPEC-storico-v1"/"riscontro.json",
            h/"BKL046-GaiaXPy-controlli-CALSPEC-v572"/"gd153_stiswfcnic_004.fits",replay])]
        exec(compile(source,str(driver),"exec"),{"__file__":str(driver),"__name__":"__main__","record_broadening":record_broadening})
    finally:
        sys.argv=original
    frozen=checked(parent/"riscontro.json","baseline")
    if replay.read_bytes()!=frozen:
        raise ValueError("Previous ACS photometry failed byte replay")

references=json.loads(frozen)["comparisons"]
summary={}
for star,content in measurements.items():
    rows=content["rows"]
    if len(rows)!=6:
        raise ValueError("Frozen exposure roster differs")
    ratios={}
    for name,details in references[star]["ratios"].items():
        a,b=name.split("/")
        bands={key:[row for row in rows if row["band"]==key] for key in (a,b)}
        if any(len(x)!=2 for x in bands.values()):
            raise ValueError("Expected two observations per band")
        sample={}
        for power in powers:
            options=[]
            for grid in range(len(steps)):
                means={key:sum(row["rates"][power][grid] for row in subset)/2 for key,subset in bands.items()}
                options.append(means[a]/means[b])
            relative=abs(options[0]/options[1]-1)
            if relative>5e-5:
                raise ValueError("Broadening grid convergence exceeds tolerance")
            sample[power]=dict(predicted=options[1],relativeGridChange=relative,
                               relativeToGaia=options[1]/details["gaiaFullGridRate"]-1.,
                               relativeToCalspecGrid=options[1]/details["calspecGaiaGridRate"]-1.)
        ratios[name]=dict(observedAperture=details["observedApertureRate"],
                          gaia=details["gaiaFullGridRate"],calspecGrid=details["calspecGaiaGridRate"],
                          powers=sample)
    summary[star]=dict(verifiedExposures=len(rows),ratios=ratios,perExposure=rows)
if set(summary)!={"GD71","GD153"}:
    raise ValueError("Star roster differs")
report=dict(schema="BKL046_ACS_GAIA_CALSPEC_GAUSSIAN_RESOLUTION_SENSITIVITY_V1",pins=pins,
            previousAcsByteReproduced=True,logSteps=steps,powers=powers,
            kernel="Gaussian in log wavelength with constant resolving power and normalized energy density",
            instrumentSpecificGaiaLsfReproduced=False,calibrationIndependentlyEstablished=False,
            summary=summary,nativeExecutions=0,scientificClosures=0)
with output.open("x",encoding="utf-8",newline="\n") as writer:
    json.dump(report,writer,sort_keys=True,indent=2,allow_nan=False)
    writer.write("\n")