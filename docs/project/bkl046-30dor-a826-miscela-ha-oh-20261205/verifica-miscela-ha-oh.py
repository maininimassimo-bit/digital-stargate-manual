"""Measure H-alpha/OH template collinearity with the archived MUSE slice LSF."""
from hashlib import file_digest
import json
from pathlib import Path
import sys
import tarfile

root,runtime,scipy,output=map(Path,sys.argv[1:])
sys.path[:0]=[str(scipy),str(runtime)]
import numpy as np
from astropy.io import fits
from scipy.special import erf


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream,"sha256").hexdigest()


def pinned(path,want):
    if digest(path)!=want:
        raise ValueError(f"{path.name}: frozen artifact differs")
    return path


cal=root/"BKL046-30Dor-A826-tabelle-effettive-ESO-20261204"
lsf=pinned(cal/"M.MUSE.2023-07-03T08-26-04.283.fits",
           "f1f6235369bce2331173a7a18a0e044627b92fb1cbfeed80715da371aaaca592")
lines=pinned(cal/"M.MUSE.2023-07-03T08-28-46.633.fits",
             "ef92a7c8373689c29ec77e88d28d5a7c5e8d3dac3702a4414786f3521f9f5f9b")
fit=pinned(root/"BKL046-30Dor-A826-NII-controllo-20261205/riscontro.json",
           "c3771a27ca556ec03662a2ec131d2d6e2c8fb11eb0ae840a272cee47a0b1c40e")
source=pinned(root/"BKL046-30Dor-A826-scipost-ingressi-20261205/cpl-plugin-muse_2.8.7+dfsg.orig.tar.xz",
              "c74a958eb3c02b3e209dcecff63700db557d2f3fd186a64d9b3df4aa5054c658")
grid=pinned(root/"BKL046-30Dor-A826-finestra-combinazione-20261205/griglia-eso-verificata/ricevuta-griglia.json",
            "454b768f2c71cfc9832ba82785a6f90c87fc3fb19e4f8eb9187a3996557e9a02")
with tarfile.open(source,mode="r:xz") as code:
    implementation=code.extractfile("muse-2.8.7/muse/muse_lsf_params.c").read().decode()
if "res->lambda_ref = 7000;" not in implementation or "sqrt(CPL_MATH_PI * 32)" not in implementation:
    raise ValueError("Reference LSF implementation differs")
with fits.open(lsf,memmap=True) as cubes:
    for ifu,extension in enumerate(cubes[1:],1):
        if (extension.name!=f"CHAN{ifu:02}.SLICE_PARAM" or len(extension.data)!=48
            or not np.array_equal(extension.data["slice"],np.arange(1,49))
            or not (extension.data["ifu"]==ifu).all()):
            raise ValueError("LSF slice table changed")
    rows=np.concatenate([hdu.data for hdu in cubes[1:]])
    if len(rows)!=1152 or not (rows["refraction"]==1.).all() or not (rows["offset"]==0.).all():
        raise ValueError("Unexpected LSF model layout")
with fits.open(lines,memmap=True) as sky_lines:
    table=sky_lines["LINES"].data
    keep=((table["group"]==3)&(table["dq"]==0)&(abs(table["lambda"]-6568.780)<.02))
    wl,flux=table["lambda"][keep].astype(float),table["flux"][keep].astype(float)
    if len(wl)!=2 or not np.allclose(sorted(wl),[6568.774,6568.786],rtol=0,atol=1e-8):
        raise ValueError("OH doublet identification differs")
    strengths=flux/flux.sum()
known=json.loads(fit.read_bytes())
ha=known["results"]["bilinear"]["target25"]["cubes"]["A826"]["joint"]["predictedComovingHaA"]
oh_shift=known["ohBarycentricShiftEnvelopeA"]["A826"]
channels=np.array(json.loads(grid.read_bytes())["airWavelengthCoreAngstrom"])
all_channels=channels[2]+np.arange(-5,6)*1.25


def lsf_profile(waves,centre):
    u=centre-7000.
    width=np.polynomial.polynomial.polyval(u,rows["lsf_width"].T)[:,None]
    h3,h4,h5,h6=(np.polynomial.polynomial.polyval(u,rows[f"hermit{i}"].T)[:,None]
                 for i in range(3,7))
    slit=rows["slit_width"][:,None]/(2*width)
    sample=rows["bin_width"][:,None]/(2*width)
    if not ((width>0)&(slit>0)&(sample>0)).all():
        raise ValueError("Invalid slice width")
    coeff=np.stack((-2.5*np.sqrt(6)*h4+1.5*np.sqrt(5)*h6,
                    10*np.sqrt(3)*h3-3*np.sqrt(15)*h5,5*np.sqrt(6)*h4-6*np.sqrt(5)*h6,
                    2*np.sqrt(15)*h5,2*np.sqrt(5)*h6),axis=0)

    def g(value):
        polynomial=np.zeros_like(value)
        for parameter in coeff[::-1]:
            polynomial=polynomial*value+parameter
        return (np.exp(-.5*value**2)+np.exp(-value**2)*polynomial/60
                +value*np.sqrt(np.pi/2)*erf(value/np.sqrt(2)))
    x=(waves[None,:]-centre)/width
    response=(g(x+slit+sample)-g(x+slit-sample)-g(x-slit+sample)+g(x-slit-sample))
    return response/(np.sqrt(32*np.pi)*sample*slit*width)


def template_stats(first,second,wave):
    # Compare shapes after projecting out a free constant and slope in each fit window.
    basis=np.stack((np.ones(len(wave)),wave-wave.mean()),axis=1)
    q,_=np.linalg.qr(basis)
    first=first-(first@q)@q.T
    second=second-(second@q)@q.T
    rho=np.sum(first*second,axis=1)/(np.linalg.norm(first,axis=1)*np.linalg.norm(second,axis=1))
    independent=1-np.clip(rho,-1,1)**2
    if np.min(independent)<=0:
        raise ValueError("Templates are numerically identical")
    def quantile(values):
        p05,med,p95=np.quantile(values,[.05,.5,.95])
        return {"p05":float(p05),"median":float(med),"p95":float(p95)}
    return {"columnsCorrelation":quantile(rho),"orthogonalEnergyFraction":quantile(independent),
            "conditionalVarianceInflation":quantile(1/independent)}


ns,weights=np.polynomial.hermite.hermgauss(15)
checks=lsf_profile(OH_AXIS:=np.linspace(6552.,6584.,721),6568.780)
areas=np.trapezoid(checks,x=OH_AXIS,axis=1)
if not np.allclose(areas,1,rtol=0,atol=1e-8):
    raise ValueError("Archived response did not normalise in the check interval")
results=[]
for n,wavelength in ((5,channels),(11,all_channels)):
    for shift in (-oh_shift,0.,oh_shift):
        sky=sum(w*lsf_profile(wavelength,centre+shift) for centre,w in zip(wl,strengths))
        for intrinsic_sigma in (0.,.25,.5,.75):
            if intrinsic_sigma:
                source_model=sum(w*lsf_profile(wavelength,ha+np.sqrt(2)*intrinsic_sigma*node)
                                 for node,w in zip(ns,weights))/np.sqrt(np.pi)
            else:
                source_model=lsf_profile(wavelength,ha)
            measurements=template_stats(source_model,sky,wavelength)
            results.append({"channels":n,"ohShiftA":shift,"hAlphaIntrinsicSigmaA":intrinsic_sigma,
                            **measurements})
report={"scope":"descriptive spectral template geometry before any model of the cube residual",
        "sourceFitSha256":digest(fit),"lsfSha256":digest(lsf),"catalogSha256":digest(lines),
        "gridReceiptSha256":digest(grid),"lsfSlices":len(rows),"haCoMovingA":ha,
        "maxLsfIntegralError":float(np.max(abs(areas-1))),
        "ohTopocentricComponentsA":wl.tolist(),"relativeCatalogWeights":strengths.tolist(),
        "cases":results,"skySubtractionRecreated":False,"scientificEquivalenceVerified":False}
with output.open("x",encoding="utf-8",newline="\n") as out:
    json.dump(report,out,sort_keys=True,indent=2)
    out.write("\n")
print(json.dumps({str(n):[min(c["columnsCorrelation"]["median"] for c in results if c["channels"]==n),
                          max(c["columnsCorrelation"]["median"] for c in results if c["channels"]==n)]
                  for n in (5,11)}))