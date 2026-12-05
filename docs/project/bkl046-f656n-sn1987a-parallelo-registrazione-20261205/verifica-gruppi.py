"""Measure detector-relative astrometry independently of the FITS WCS and Gaia matches."""
from hashlib import file_digest
import json
from pathlib import Path
import sys
import warnings

FILES={
 "icd602d1q-flc.fits":"73bd2c5ecae1b7bfe38d986595f6e569e1d6291f30a0a8dfedf4e947560cdbee",
 "icd603g1q-flc.fits":"3e06a9d764c11f5fae70e1c81edfb9ff3b30b8532cdf1c83dc4145e637348dac",
}


def pinned(path,pin):
    with path.open("rb") as stream:
        if file_digest(stream,"sha256").hexdigest()!=pin:
            raise ValueError(f"Image changed: {path.name}")
    return path


def main():
    directory,runtime,scipy,output=map(Path,sys.argv[1:])
    sys.path[:0]=[str(runtime),str(scipy)]
    from astropy.io import fits
    from astropy.wcs import WCS,FITSFixedWarning
    import numpy as np
    from scipy.ndimage import gaussian_filter
    warnings.filterwarnings("ignore",category=FITSFixedWarning)

    def peak(a,b,window):
        power=np.fft.fft2(b)*np.conj(np.fft.fft2(a))
        amplitude=np.abs(power)
        power=power/np.maximum(amplitude,np.max(amplitude)*1e-10)
        values=np.fft.ifft2(power).real
        shifts=np.arange(-window,window+1)
        around=values[np.ix_(shifts%values.shape[0],shifts%values.shape[1])]
        y,x=np.unravel_index(np.argmax(around),around.shape)
        mask=(shifts[None,:]-shifts[x])**2+(shifts[:,None]-shifts[y])**2>3**2
        strongest=float(around[y,x])
        alternate=float(np.max(around[mask]))
        median=float(np.median(around[mask]))
        std=1.4826*float(np.median(np.abs(around[mask]-median)))
        return [int(shifts[x]),int(shifts[y])], strongest/max(alternate,np.finfo(float).eps), (strongest-median)/std, around

    def feature(values,quality):
        valid=np.isfinite(values)&np.isin(quality,(0,64))
        positive=float(np.mean(valid))
        if positive<.5:
            return None,positive
        filled=np.where(valid,values,np.median(values[valid])).astype(float)
        filtered=filled-gaussian_filter(filled,3)
        cap=float(np.quantile(np.abs(filtered[valid]),.995))
        if cap<=0:
            return None,positive
        filtered=np.clip(filtered,-cap,cap)
        filtered[~valid]=0
        win=np.hanning(filled.shape[0])
        return filtered*win[:,None]*win[None,:],positive

    rng=np.random.default_rng(20261205)
    fixture=rng.normal(size=(64,64))
    expected=[4,-3]
    b=np.roll(fixture,shift=(expected[1],expected[0]),axis=(0,1))
    found,_,_,_=peak(fixture,b,8)
    if found!=expected:
        raise ValueError("Phase-registration sign convention differs")

    path_a,path_b=(pinned(directory/name,pin) for name,pin in FILES.items())
    records=[]
    with fits.open(path_a,memmap=True) as a, fits.open(path_b,memmap=True) as b:
        for chip in (1,2):
            s1,s2=[next(s for s in h if s.name=="SCI" and s.header["CCDCHIP"]==chip) for h in (a,b)]
            if s1.shape!=s2.shape or s1.shape!=(2051,4096):
                raise ValueError("Unexpected detector geometry")
            q1,q2=(a["DQ",s1.ver],b["DQ",s2.ver])
            w1,w2=(WCS(s1.header,a).celestial,WCS(s2.header,b).celestial)
            observations=[]
            grouped={0:[],1:[]}
            for row,y in enumerate((480,1024,1568)):
                for col,x in enumerate((480,1264,2048,2832,3616)):
                    section=np.s_[y-256:y+256,x-256:x+256]
                    first,v1=feature(s1.section[section],q1.section[section])
                    second,v2=feature(s2.section[section],q2.section[section])
                    if first is None or second is None:
                        observations.append({"center":[x,y],"validFractions":[v1,v2],"accepted":False})
                        continue
                    wcs=(w2.all_world2pix(w1.all_pix2world([[x,y]],0),0)[0]-[x,y]).tolist()
                    shift,ratio,snr,correlation=peak(first,second,32)
                    grouped[(row+col)%2].append((correlation,wcs))
                    ok=bool(ratio>=1.3 and snr>=10 and max(map(abs,shift))<32)
                    observations.append({"center":[x,y],"validFractions":[v1,v2],"accepted":ok,
                                         "imageShiftXY":shift,"wcsShiftXY":wcs,"peakRatio":ratio,"peakSnr":snr})
            accepted=[t for t in observations if t["accepted"]]
            delta=[np.asarray(t["imageShiftXY"])-t["wcsShiftXY"] for t in accepted]
            train, test=grouped[0],grouped[1]
            if min(len(train),len(test))<6:
                raise ValueError("Insufficient independent tile support")
            def aggregate(group):
                normalized=[]
                for matrix,_ in group:
                    center=float(np.median(matrix))
                    scale=1.4826*float(np.median(np.abs(matrix-center)))
                    normalized.append((matrix-center)/scale)
                return np.median(normalized,axis=0)
            fit,hold=aggregate(train),aggregate(test)
            fy,fx=np.unravel_index(np.argmax(fit),fit.shape)
            hy,hx=np.unravel_index(np.argmax(hold),hold.shape)
            mx,my=np.rint(np.median([wcs for _,wcs in test],axis=0)).astype(int)+32
            shifts_xy=[int(fx-32),int(fy-32)]
            held_shift=[int(hx-32),int(hy-32)]
            delta_wcs=np.asarray(shifts_xy)-np.median([wcs for _,wcs in test],axis=0)
            records.append({"chip":chip,"tiles":observations,"acceptedTiles":len(accepted),
                "trainingTiles":len(train),"heldTiles":len(test),
                "trainingShiftXY":shifts_xy,"heldShiftXY":held_shift,
                "imageMinusWcsXY":delta_wcs.tolist(),
                "heldScoreAtTrainingPeak":float(hold[fy,fx]),
                "heldScoreAtWcsPeak":float(hold[my,mx]),
                "heldPeakScore":float(hold[hy,hx]),
                "medianResidualXY":np.median(delta,axis=0).tolist() if delta else None,
                "p90ResidualPx":float(np.quantile(np.linalg.norm(delta,axis=1),.9)) if delta else None})
    for name,pin in FILES.items():
        pinned(directory/name,pin)
    result={"schema":"BKL046_SN1987A_F656N_RELATIVE_REGISTRATION_FOLDS_V2","fitsSha256":FILES,
            "fixtureShiftXY":expected,"chips":records,"photometryChanged":False,"scientificClosure":False}
    with output.open("x",encoding="utf-8",newline="\n") as out:
        json.dump(result,out,sort_keys=True,indent=2,allow_nan=False)
        out.write("\n")


if __name__=="__main__":
    main()
