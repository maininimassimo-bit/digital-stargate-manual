"""Resolve spatial scale in the locked September dark group-holdout study."""
from hashlib import sha256
import json
from pathlib import Path
import sys

runtime, scipy_site, out = map(Path, sys.argv[1:])
upstream = Path(__file__).parent.parent / "BKL051-F06-profilo-settembre-gruppo-riservato-20261204"
reader = upstream / "verifica.py"
source = reader.read_bytes()
source_pin = "4f9ca548413edf94569b396a037c64356b4e03e454a144554893fa06b387652e"
if sha256(source).hexdigest()!=source_pin:
    raise ValueError("Pinned group extraction differs")
archived = (upstream/"riscontro.json").read_bytes()
result_pin = "ac1a957b55ba1f21220e9dfac02d971a68801478b6cd976f44cb1571caa54524"
if sha256(archived).hexdigest()!=result_pin:
    raise ValueError("Pinned group extraction report differs")
prior = json.loads(archived)
prefix, marker, _ = source.decode("utf-8-sig").partition("\nmodes = {}")
if not marker:
    raise ValueError("Pinned analysis boundary differs")
sys.path.insert(0,str(scipy_site))
sys.argv=[str(reader),str(runtime),str(out)]
scope={"__file__":str(reader),"__name__":"ds_group_spectral_reader"}
exec(compile(prefix,str(reader),"exec"),scope)
np, restrict, evaluate, data = (scope[name] for name in ("np","restrict","evaluate","data"))
from scipy.fft import dct, idct

choice = (0,0,0,0)
for mode, old in prior["alternatives"].items():
    if evaluate(restrict(data,mode),choice)!=old["groups"]:
        raise ValueError("Pinned original rank or projection changed")
inner = restrict(data,"exclude64RowsAtBothEnds")
length = inner.shape[-1]
coeff = dct(inner,axis=-1,type=2,norm="ortho")
reconstruction = idct(coeff,axis=-1,type=2,norm="ortho")
error = float(np.max(np.abs(reconstruction-inner)))
if error>1e-10:
    raise ValueError("DCT replay error")
frequency = np.arange(length)
period = np.divide(2*length,frequency,out=np.full(length,np.inf),where=frequency>0)
period_sets = {
    "2to16Rows":(period>=2)&(period<16),
    "16to64Rows":(period>=16)&(period<64),
    "64to256Rows":(period>=64)&(period<256),
    "atLeast256Rows":(period>=256)&(frequency>0),
}
if not np.array_equal(sum(mask.astype(int) for mask in period_sets.values()),(frequency>0).astype(int)):
    raise ValueError("Spatial intervals do not partition non-DC modes")
energy = np.sum(coeff[:,:,1:]**2,axis=-1)
results = {}
for name, mask in period_sets.items():
    band = coeff[:,:,mask]
    results[name] = dict(coefficients=int(mask.sum()),groups=evaluate(band,choice),
                         firstFrameBandEnergyFraction=[float(x) for x in (np.sum(band**2,axis=-1)/energy)[:,0]])
phase_results = {}
for width in (16,32,64,128):
    removed_all, residual_all = [], []
    for phase in range(width):
        stops = [0]+list(range(phase or width,length,width))+[length]
        smooth = np.empty_like(inner)
        for a,b in zip(stops[:-1],stops[1:],strict=True):
            smooth[:,:,a:b] = inner[:,:,a:b].mean(axis=-1,keepdims=True)
        for profile, values in ((smooth,removed_all),(inner-smooth,residual_all)):
            ranks=[row["rank"] for row in evaluate(profile,choice)]
            values.append(ranks)
    phase_results[str(width)] = dict(meanOnlyRanksByPhase=removed_all, residualRanksByPhase=residual_all)
outdata = dict(schema="BKL051_F06_SEPTEMBER_ROW_SCALE_HOLDOUT_V1",groups=[g["filter"] for g in prior["groups"]],
               originalRanksReplayed=True,readerSha256=source_pin,previousResultSha256=result_pin,
               dctRoundTripMaxAdu=error,usableRows=length,periodBands=results,blockPhases=phase_results,
               diagnosticOnly=True,causalEffectIdentified=False,transferQualified=False,
               scientificClosures=0,nativeExecutions=0)
with out.open("x",encoding="utf-8",newline="\n") as f:
    print(json.dumps(outdata,indent=2,sort_keys=True,allow_nan=False),file=f)
