"""Compare empirical ZTF pixel-difference noise with a header-based shot-noise reference."""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys
import warnings

CONTROL = "73fd708c43cd814322d7d57261c5707301743c1709c7aef053690b12e253aa63"
ACQUISITION = "72e7d371638278b27e763d8e58cf5c0c313388f3fc01613a710d53903fa4ba20"
NORMAL_MAD = 0.6744897501960817


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sha(raw):
    return sha256(raw).hexdigest()


def variance(samples, ok, lag, minimum, np):
    positions = np.arange(0, samples.shape[1]-lag, 2*lag)[:,None] + np.arange(lag)
    first, second = positions.ravel(), (positions+lag).ravel()
    require(len(second)==samples.shape[1]//2, "Unbalanced difference pairs")
    valid=ok[:,first]&ok[:,second]
    if np.count_nonzero(valid)<minimum*valid.size:
        return np.nan
    differences=(samples[:,second]-samples[:,first])[valid]
    mad=np.median(np.abs(differences-np.median(differences)))
    return float((mad/(np.sqrt(2)*NORMAL_MAD))**2)


def tiles(poses, center, bright, protocol, SkyCoord, np):
    half=protocol["tilesPx"]//2
    assert 2*half==protocol["tilesPx"]
    anchor=poses[bright][3]
    px,py=anchor.world_to_pixel(SkyCoord(*center,unit="deg"))
    yy,xx=np.meshgrid(protocol["centerOffsetsPx"],protocol["centerOffsetsPx"],indexing="ij")
    coords=anchor.pixel_to_world(xx.ravel()+px,yy.ravel()+py)
    profiles={}
    for exposure,(science,dq,header,wcs) in poses.items():
        gain,noise=float(header["GAIN"]),float(header["READNOI"])
        require(gain>0 and noise>=0,"Nonphysical detector metadata")
        x,y=wcs.world_to_pixel(coords)
        value=np.full((2+2*len(protocol["lagsPx"]),len(x)),np.nan)
        for i in np.flatnonzero(np.isfinite(x)&np.isfinite(y)):
            sx,sy=round(float(x[i])),round(float(y[i]))
            if not (half<=sx<=science.shape[1]-half and half<=sy<=science.shape[0]-half):
                continue
            roi=slice(sy-half,sy+half),slice(sx-half,sx+half)
            data=science[roi].astype(float)
            ok=np.isfinite(data)&(dq[roi]==0)
            if np.count_nonzero(ok)<protocol["minimumFiniteDqZeroPixelFraction"]*ok.size:
                continue
            sky=float(np.median(data[ok]))
            if sky<=0:
                continue
            vals=[sky,sky/gain+(noise/gain)**2]
            for lag in protocol["lagsPx"]:
                vals.extend([variance(data,ok,lag,protocol["minimumValidPairFraction"],np),
                             variance(data.T,ok.T,lag,protocol["minimumValidPairFraction"],np)])
            value[:,i]=vals
        profiles[exposure]=(value,gain,noise)
    return profiles


def comparisons(profile, bright, protocol, np):
    first,gain0,noise0=profile[bright]
    reports={}
    for date,(other,gain1,noise1) in profile.items():
        if date==bright:
            continue
        rows=np.isfinite(first).all(axis=0)&np.isfinite(other).all(axis=0)
        n=int(np.count_nonzero(rows))
        if n<protocol["minimumCommonCells"]:
            reports[date]={"qualified":False,"commonCells":n}
            continue
        ref=first[:,rows]
        base=other[:,rows]
        require(np.all(ref[2:]>0)&np.all(base[2:]>0),"Degenerate variance estimate")
        names=[lab for lag in protocol["lagsPx"] for lab in (f"horizontalLag{lag}",f"verticalLag{lag}")]
        expected=ref[1]-base[1]
        estimates={}
        for index,label in enumerate(names,2):
            diff=ref[index]-base[index]
            estimates[label]={"medianObservedVarianceRatio":float(np.median(ref[index]/base[index])),
                "medianObservedVarianceIncreaseDn2":float(np.median(diff)),
                "medianDifferenceFromHeaderIncreaseDn2":float(np.median(diff-expected)),
                "medianBrightVarianceToHeaderReference":float(np.median(ref[index]/ref[1])),
                "medianOtherVarianceToHeaderReference":float(np.median(base[index]/base[1]))}
        reports[date]={"qualified":True,"commonCells":n,"gainEPerDn":[gain0,gain1],"readNoiseE":[noise0,noise1],
            "medianHeaderVarianceRatio":float(np.median(ref[1]/base[1])),
            "medianHeaderVarianceIncreaseDn2":float(np.median(expected)),
            "medianSkyIncreaseDn":float(np.median(ref[0]-base[0])),"estimates":estimates}
    return reports


def self_test(np):
    rng=np.random.default_rng(591)
    samples=rng.normal(100,3,(4096,32))
    valid=np.ones_like(samples,dtype=bool)
    for lag in (1,4,8):
        result=variance(samples,valid,lag,.7,np)
        require(abs(result-9)<.25,"Variance fixture differs")


def main(source, controls, runtime, proto, output):
    sys.path.insert(0,str(runtime))
    from astropy.coordinates import SkyCoord
    from astropy.io import fits
    from astropy.wcs import FITSFixedWarning,WCS
    import numpy as np
    require(np.__version__=="2.3.5","Runtime differs")
    warnings.filterwarnings("ignore",category=FITSFixedWarning)
    self_test(np)
    require(sha((controls/"misura.py").read_bytes())==CONTROL,"Control source differs")
    api=runpy.run_path(str(controls/"misura.py"))
    protocol_raw=proto.read_bytes()
    protocol=json.loads(protocol_raw)
    plan=json.loads(api["read"](controls/"piano-controlli.json",api["PLAN"]))
    acquisition=json.loads(api["read"](controls/"ritagli/acquisizione.json",ACQUISITION))
    require(acquisition["planSha256"]==api["PLAN"],"Wrong acquisition plan")
    original,poses={},{8:{}}
    for item in json.loads(api["read"](source/"acquisizione-v3.json",api["SCIENCE"]))["inputs"]:
        if item["field"]=="M20":
            original.setdefault(item["referenceId"],{})[item["role"]]=item
    for exposure,pair in original.items():
        args=[api["read"](source/"ritagli"/pair[role]["path"],pair[role]["sha256"],pair[role]["bytes"])
              for role in ("science","mask")]
        poses[8][exposure]=api["paired_input"](args,fits,WCS,np)
    acquired={}
    for row in acquisition["cutouts"]:
        if "name" in row:
            acquired.setdefault(row["ccd"],{}).setdefault(row["exposure"],{})[row["role"]]=row
    for ccd,series in acquired.items():
        poses[ccd]={}
        for exposure,pair in series.items():
            if set(pair)=={"sciimg","mskimg"}:
                args=[api["read"](controls/"ritagli"/pair[role]["name"],pair[role]["sha256"],pair[role]["bytes"])
                      for role in ("sciimg","mskimg")]
                pose=api["paired_input"](args,fits,WCS,np)
                require(abs(pose[2]["OBSJD"]-poses[8][exposure][2]["OBSJD"])<=1e-8,"Controls are not simultaneous")
                poses[ccd][exposure]=pose
    centers={row["ccd"]:row["cutoutCenter"] for row in plan["selected"]}
    centers[8]=[269.84143817285417,-24.684923925066354]
    bright=api["BRIGHT"]
    reports={}
    for ccd,exposures in poses.items():
        require(bright in exposures,"Bright date absent")
        reports[str(ccd)]=comparisons(tiles(exposures,centers[ccd],bright,protocol,SkyCoord,np),bright,protocol,np)
    result=dict(schema="BKL046_ZTF_SIMULTANEOUS_SKY_NOISE_SCREEN_V1",baselineControlSha256=CONTROL,
                acquisitionSha256=ACQUISITION,protocolSha256=sha(protocol_raw),brightExposure=bright,ccds=reports,
                headerVarianceReferenceQualified=False,independentCausalAttribution=False,scientificClosures=0,nativeExecutions=0)
    with output.open("x", encoding="utf-8", newline="\n") as writer:
        json.dump(result,writer,sort_keys=True,indent=2)
        writer.write("\n")


if __name__=="__main__":
    main(*(Path(value) for value in sys.argv[1:]))
