"""Test the recovered ninth long SMP31 exposure against the previously frozen proxy."""
from hashlib import sha256
import json
from pathlib import Path
import sys

from astropy import units as u
import numpy as np


ROOT=Path(__file__).parent.parent
NATIVE=ROOT/"BKL046-DeMCELS-SMP31-recupero-reale-controllo-590s-20261206"
RECOVERED=ROOT/"BKL046-DeMCELS-SMP31-file-esclusi-20261206"
SPATIAL=ROOT/"BKL046-DeMCELS-SMP31-recupero-residui-spaziali-20261206"
PINS={
    "nativeCode":"619e86929c7d6b487ecbb646e101954207f4de3ed7b55790a677ec71adc3bd9c",
    "recoveredReport":"8a23314c35e2e460c89a756b299e559209825d92a2536d677148546a5c785d21",
    "spatialCode":"c7b3240beb3dd49e0650aa86f6f8cf612dea4589611e799ba6bd682f71a204ef",
}
LONG="c4d_190109_050549"
SHORT="c4d_190109_045932"


def read(path,key):
    val=path.read_bytes()
    if sha256(val).hexdigest()!=PINS[key]:
        raise ValueError(f"{path.name}: fingerprint differs")
    return val


def scoped(path,key):
    ctx={"__name__":"pinned_code","__file__":str(path)}
    exec(compile(read(path,key),str(path),"exec"),ctx)
    return ctx


def adapter(r):
    return dict(observation=r["observation"],measurement=r["measurements"],
                scienceDetector=r["scienceSubset"],fullMask=r["fullMask"],
                detectorsContainingSource=[dict(actualFitsHduIndex=r["actualHduIndex"])])


def run():
    core=scoped(NATIVE/"verifica.py","nativeCode")
    calc=scoped(SPATIAL/"verifica.py","spatialCode")["spatial"]
    archive=json.loads(read(RECOVERED/"riscontro.json","recoveredReport"))
    extra={(r["observation"],r["version"]):r for r in archive["observations"]}
    assert extra.keys()=={(ob,v) for ob in (LONG,SHORT) for v in ("req","vx")}
    control,photo,psf,align,cal_code,mask,wing,gauss=(core["program"](x) for x in
        ("control","photometry","psf","align","calibrationCode","mask","wing","gaussian"))
    stars=cal_code["candidates"](core["read"]("catalog")[1])
    cal=json.loads(core["read"]("calibration")[1])
    train,held=set(cal["trainingSourceIds"]),set(cal["holdoutSourceIds"])
    assert {s for s,_ in stars}==train|held and not train&held
    rows={r["observation"]:r for r in json.loads(core["read"]("detectors")[1])["observations"]}
    proxy=core["C"]
    prior={r["observation"]:r for r in cal["shortExposures"]}
    assert len(prior)==6 and SHORT not in prior and LONG not in rows
    point=mask["SOURCE"]

    def prepare(directory,row):
        frame=photo["prepare"](directory,row)
        stamp=mask["load_short"](directory,row,1,lambda _d,_r:frame)
        stars_measured=align["stars_measure"](frame,stars,photo,psf)
        width,n=control["widths"](frame,stars,train,psf)
        return frame,stamp,stars_measured,width,n

    cframe,ref,reference_stars,cwidth,_=prepare(core["DETECTORS"],rows[proxy])
    x,y=ref["firstPixel"]
    ny,nx=ref["valid"].shape
    assert np.all(cframe[1][y:y+ny,x:x+nx][ref["r"]<=3.5]==0)
    del cframe
    base={}
    for s in sorted(prior):
        frame,stamp,measurements,_,_=prepare(core["DETECTORS"],rows[s])
        base[s]=(stamp,measurements,prior[s])
        del frame
    outcomes={}
    for version in ("req","vx"):
        assert extra[LONG,version]["exposureSeconds"]==800 and extra[SHORT,version]["exposureSeconds"]==30
        frame,target,long_stars,tw,width_count=prepare(RECOVERED,adapter(extra[LONG,version]))
        loaded_photo=photo|{"prepare":lambda _folder,_row:frame}
        long_record=cal_code["detector"](RECOVERED,adapter(extra[LONG,version]),stars,loaded_photo,psf)
        x,y=target["firstPixel"]
        ny,nx=target["valid"].shape
        dq=frame[1][y:y+ny,x:x+nx].copy()
        fill_mask=np.isin(dq,(3,4))
        assert np.any(fill_mask&(target["r"]<=1.5))
        del frame
        new_frame,short_stamp,short_stars,_,_=prepare(RECOVERED,adapter(extra[SHORT,version]))
        loaded_photo=photo|{"prepare":lambda _folder,_row:new_frame}
        short_record=cal_code["detector"](RECOVERED,adapter(extra[SHORT,version]),stars,loaded_photo,psf)
        templates=base|{SHORT:(short_stamp,short_stars,short_record)}
        del new_frame

        reference_fit=align["estimate"](reference_stars,long_stars,train,held)
        cp=reference_fit["photometry"][0]["scale"]
        east,north=reference_fit["shiftEastNorthArcsec"]
        target_sky=target["sky"].spherical_offsets_by(-east*u.arcsec,-north*u.arcsec)
        var=max(np.linalg.eigvalsh(tw)[-1],np.linalg.eigvalsh(cwidth)[-1])+.015
        common=var*np.eye(2)
        filtered,_=wing["broaden"](ref,common-cwidth,gauss["kernel"],point)
        projected,pvalid=mask["project_template"](target|{"sky":target_sky},filtered)
        proxy_data=cp*projected
        cases=[]
        for name,(stamp,measure,record) in sorted(templates.items()):
            candidate=cal_code["scales"](long_record,record,train,held)
            if not candidate.get("positiveBroadeningOnlyCompatible") or "relativeFluxScale" not in candidate:
                cases.append(dict(short=name,calibration=candidate,exclusion="Photometry or PSD broadening criterion"))
                continue
            try:
                fit=align["estimate"](measure,long_stars,train,held)
            except ValueError as exc:
                cases.append(dict(short=name,calibration=candidate,exclusion=str(exc)))
                continue
            scale=fit["photometry"][0]["scale"]
            assert abs(scale/candidate["relativeFluxScale"]-1)<1e-12
            se,sn=fit["shiftEastNorthArcsec"]
            aligned=target["sky"].spherical_offsets_by(-se*u.arcsec,-sn*u.arcsec)
            diff=np.asarray(candidate["differentialPsfSkyCovarianceArcsec2"])
            widened,_=wing["broaden"](stamp,diff,gauss["kernel"],point)
            tpl,valid=mask["project_template"](target|{"sky":aligned},widened)
            fill=fill_mask&valid
            fitsupport=target["valid"]|fill
            merged=np.where(target["valid"],target["intensity"],np.where(fill,tpl*scale,0))
            restored,_=wing["broaden"](target|{"intensity":merged,"valid":fitsupport},common-tw,gauss["kernel"],point)
            try:
                result=calc(target,restored["intensity"],proxy_data,pvalid&restored["valid"],point)
            except AssertionError:
                cases.append(dict(short=name,calibration=candidate,exclusion="Insufficient shared support or nonpositive flux"))
                continue
            cases.append(dict(short=name,usedNewShortExposure=name==SHORT,calibration=candidate,
                              referenceAlignment=fit["shiftEastNorthArcsec"],radii=result))
        assert len(cases)==7
        outcomes[version]=dict(qualifiedCases=sum("radii" in r for r in cases),
                               commonFwhmArcsec=float(np.sqrt(8*np.log(2)*var)), targetWidthTrainingCount=width_count,
                               referenceScale=cp, cases=cases)
    return dict(schema="BKL046_SMP31_NINTH_SATURATED_OBSERVATION_REFERENCE_TEST_V1",pins=PINS,
                observation=LONG, newlyAvailableShort=SHORT, processingVersionsAreNotIndependentExposures=True,
                reference=proxy,repurposedOriginalThresholdsWithoutNebularFitting=True,
                sameExposureTruthAvailable=False,scientificClosure=False,outcomes=outcomes)


if __name__=="__main__":
    result=run()
    with Path(sys.argv[1]).open("x",encoding="utf-8",newline="\n") as out:
        json.dump(result,out,indent=2,allow_nan=False)
        out.write("\n")

