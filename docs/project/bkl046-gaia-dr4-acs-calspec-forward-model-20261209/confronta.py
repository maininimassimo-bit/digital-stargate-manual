from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

local,h,output,simulation=map(Path,sys.argv[1:])
parent=local/"BKL046-GaiaXP-ACS-fotometria-standard-v1"
pins={
    "driver":"7f429019605c019c24cb8990b708866d7913497ce54505d97daac43b45f58890",
    "baseline":"d37b9f5e062e626ac33c550d82f52ce8ed1e4b7c3e65323d15c1e082d1dcd852",
}
ids={"GD71":3348071631670500736,"GD153":3944400490365194368}
sim=json.loads(simulation.read_bytes())
assert sim["release"]=="dr4" and sim["observedDr4"] is False
spectra={int(row["source_id"]):row["flux"] for row in sim["spectra"]}
measurements={star:[] for star in ids}

def checked(path,key):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=pins[key]:
        raise ValueError(f"Pin differs: {key}")
    return raw

def record_broadening(np,star,row,chain,wavelengths,ref,grid,plan,synthesize):
    wave=np.array(sim["sampling_nm"])*10
    np.testing.assert_array_equal(wave,grid)
    flux=np.asarray(spectra[ids[star]])*100
    values,_,_=synthesize(chain,grid,[flux],plan)
    if not np.isfinite(values[0]) or values[0]<=0:
        raise ValueError("Invalid synthesized count rate")
    measurements[star].append(dict(band=row["band"],mjd=row["startMjd"],rate=float(values[0])))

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
for star,rows in measurements.items():
    if len(rows)!=6:
        raise ValueError("Frozen exposure roster differs")
    ratios={}
    for name,details in references[star]["ratios"].items():
        a,b=name.split("/")
        bands={key:[row["rate"] for row in rows if row["band"]==key] for key in (a,b)}
        if any(len(x)!=2 for x in bands.values()):
            raise ValueError("Expected two observations per band")
        synthetic=sum(bands[a])/sum(bands[b])
        ratios[name]=dict(observedAcsAperture=details["observedApertureRate"],
                          observedGaiaDR3=details["gaiaFullGridRate"],
                          calspecSameGrid=details["calspecGaiaGridRate"],
                          officialSimulationDR4=synthetic,
                          relativeToObservedDR3=synthetic/details["gaiaFullGridRate"]-1.,
                          relativeToCalspec=synthetic/details["calspecGaiaGridRate"]-1.)
    summary[star]=dict(ratios=ratios,perExposure=rows)
report=dict(schema="BKL046_ACS_CALSPEC_DR4_OFFICIAL_FORWARD_MODEL_V1",
            pins=pins,simulationSha256=sha256(simulation.read_bytes()).hexdigest(),
            previousAcsByteReproduced=True,observedGaiaDR4Used=False,
            calibrationIndependentlyEstablished=False,summary=summary,
            nativeExecutions=0,scientificClosures=0)
with output.open("x",encoding="utf-8",newline="\n") as writer:
    json.dump(report,writer,sort_keys=True,indent=2,allow_nan=False)
    writer.write("\n")