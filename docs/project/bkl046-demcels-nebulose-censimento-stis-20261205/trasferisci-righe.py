"""Test reciprocal on-tile kernel transfer after comparable line mixing."""
from hashlib import sha256
import io
import json
from pathlib import Path
import runpy
import sys
import warnings

from astropy.coordinates import SkyCoord
from astropy.io import fits
from astropy.wcs import FITSFixedWarning, WCS
import numpy as np


PINS={
    "smp27Inventory":"05f8dd7790f79df41aaf5c6c0e84ae4a15a27eeec76e8a09a07411d81a033db7",
    "smp27Projection":"b606373263027b9e57ec2983884dd75a41c797c52da37e6331b37052bbaa779f",
    "confronto.json":"e2ddfca672280170b96964f00bc2d5d6825e7dae28b13a5eb7f95cba08e7c70f",
    "doppietto-verificato.json":"db4c0f011f32812df0969fd25ccc5e1c710a59a2e2eda38218ee11fcdb90fdbc",
    "profili-stis.json":"192e9da2a7fdc15069ee8b684ce230c56b6f166aae9b1c09d8dabc68825651a0",
    "righe-pesate.json":"47b153eb041ec57eba9635cc1280fc8c96589c23f4e6f84bb0bf85f28362cafa",
    "estendi-griglia.py":"17d0dfe37ce223c632bc664786640ad27b3427c18606ab98fd431f50388daec6",
    "misura-stis.py":"14441db64169e67a9246e20b346dc17cc1d5e2f7fb3cfc231a6c106a1e1fb50c",
    "misura-doppietto.py":"31570978695b7b2794be00ad789b867c9f8cdbf34f163b1897a41ce828c9467d",
    "pesa-righe.py":"1856de468687b8b6e1349adff478f8a70ce6f7d28d582d100f8de026407d3082",
}
TILE="LMC_c35_T16"
LINES=("Halpha","NII6548","NII6584")
MODES=("HalphaOnly","filter_air")


def pin(path, tag=None):
    raw=path.read_bytes()
    assert sha256(raw).hexdigest()==PINS[tag or path.name],path
    return raw


def import_reference(root,name):
    path=root/name
    pin(path)
    return runpy.run_path(str(path))


def smp27_lines(root,extractor,recipe):
    src=root/"BKL046-SMP27-HST-STIS-riferimento-Halpha-20261205"
    inventory=json.loads(pin(src/"riscontro.json","smp27Inventory"))
    sources={x["file"]:x for x in inventory["files"]}
    direct=sources["o5bm30010_crj.fits"]
    sky=SkyCoord("05:07:54.90","-66:57:46.1",unit=("hourangle","deg"))
    with fits.open(io.BytesIO(extractor["read"](src/direct["file"],direct["sha256"],direct["bytes"]))) as ff:
        x,cy=WCS(ff["SCI",1].header).celestial.world_to_pixel(sky)
    nominal=round(float(cy))
    rows=nominal+np.arange(-27,28)
    outer=nominal+np.r_[-74:-46,47:75]
    items=[extractor["spectrogram"](src/name,sources[name]) for name in
           ("o5bm30020_crj.fits","o5bm30diq_flt.fits")]
    long,short=items
    wave=long["wave"]
    assert np.array_equal(wave,short["wave"]) and long["angle"]==short["angle"]
    masks=[(r["dq"]==0)&np.isfinite(r["rate"])&np.isfinite(r["err"])&(r["err"]>0) for r in items]
    common=np.logical_and.reduce(masks)
    scatter=np.hypot(long["err"]/long["exposure"],short["err"]/short["exposure"])
    excess=short["rate"]-long["rate"]
    spikes=common&(excess>8*scatter)&(excess>0.15*np.maximum(long["rate"],0))
    search=(wave>=6563)&(wave<=6576)
    strength=np.where(common[np.ix_(rows,search)],long["rate"][np.ix_(rows,search)],0).sum(axis=0)
    center=float(wave[search][np.argmax(strength)])
    derived=[]
    for item,mask in zip(items,masks,strict=True):
        flux=[]
        for key in LINES:
            line_center=center+recipe["PREDICTED_OFFSETS"][key]
            profile,_,_=recipe["line"](item,mask,common&~spikes,wave,line_center,rows,outer,5.5)
            flux.append(profile)
        flux=np.array(flux)
        counts=flux[:,abs(rows-nominal)<=20].sum(axis=1)
        derived.append(dict(file=item["file"],lineCountRates=counts.tolist(),lineProfiles=flux.tolist()))
    position=dict(directXY=[float(x),float(cy)],profiles=[{k:long[k] for k in ("arcsecPerRow","angle")}])
    return position,rows,derived


def transfer_fit(engine,x,y,bank,widths,shifts,fit_width):
    ix,=np.flatnonzero(widths==round(fit_width*100))
    return engine["fit"](x,y,bank[ix:ix+1],widths[ix:ix+1],shifts,1.4)


def main(root,output):
    warnings.filterwarnings("ignore",category=FITSFixedWarning)
    here=Path(__file__).parent
    engine=import_reference(here,"estendi-griglia.py")
    extract=import_reference(here,"misura-stis.py")
    recipe=import_reference(here,"misura-doppietto.py")
    weighted=import_reference(here,"pesa-righe.py")
    result=json.loads(pin(here/"righe-pesate.json"))
    scenario=next(x for x in result["relativeResponseByConventionAndVelocity"]["air"] if x["velocityKmS"]==250)
    weights={"HalphaOnly":np.array((1.,0.,0.)),"filter_air":np.array(scenario["weights"])}
    refpos,y27,lines27=smp27_lines(root,extract,recipe)
    basis30,=[r for r in json.loads(pin(here/"profili-stis.json"))["targets"] if r["target"]=="LMC-SMP-30"]
    source30,=[r for r in json.loads(pin(here/"doppietto-verificato.json"))["rows"] if r["target"]=="LMC-SMP-30"]
    lines30=[]
    for item in source30["spectra"]:
        trial,=[v for v in item["trials"] if v["halfWindowAngstrom"]==5.5 and v["shortExcursionMaskUsed"]]
        lines30.append(dict(file=item["file"],lineProfiles=[trial["lines"][line]["profileCountsPerSecond"] for line in LINES]))
    repro=root/"BKL046-SMP27-proiezione-STIS-DeMCELS-20261205"/"riscontro.json"
    old27=json.loads(pin(repro,"smp27Projection"))
    old30=json.loads(pin(here/"confronto.json"))
    test27=[r for r in old27["rows"] if r["tile"]==TILE]
    test30=[r for r in old30["rows"] if r["tile"]==TILE and r["target"]=="LMC-SMP-30"]
    assert len(test27)==len(test30)==4
    x=np.array(test27[0]["positionArcsec"])
    widths=np.arange(19,302,2)
    shifts=np.arange(-240,241,2)
    cases=[]
    for mode in MODES:
        transfer=[]
        for label,basis,yread,profiles,tests in (
            ("SMP27",refpos,y27,lines27,test27),
            ("SMP30",basis30,np.array(source30["spectra"][0]["detectorRows"]),lines30,test30)):
            for idx,profile in enumerate(profiles):
                bank=weighted["profile_bank"](engine,basis,yread,weights[mode]@np.array(profile["lineProfiles"]),x,widths,shifts)
                for case in tests:
                    assert np.array_equal(x,case["positionArcsec"])
                    observed=np.array(case["deMcelsProfile"])
                    fit=engine["fit"](x,observed,bank,widths,shifts,1.4)
                    assert fit["status"]=="FIT" and not fit["widthAtSearchBoundary"] and not fit["shiftAtSearchBoundary"]
                    key=(idx,case["halfProjectionWidthArcsec"],tuple(case["backgroundRingArcsec"]))
                    transfer.append((label,profile["file"],key,fit,bank,observed))
        for label,file,key,fit,bank,observed in transfer:
            other,=[pair for pair in transfer if pair[0]!=label and pair[2]==key]
            transplanted=transfer_fit(engine,x,observed,bank,widths,shifts,other[3]["widthArcsec"])
            assert transplanted["status"]=="FIT"
            cases.append(dict(target=label,stisFile=file,mode=mode,halfProjectionWidthArcsec=key[1],
                              backgroundRingArcsec=key[2],local=fit,fromOtherObject=transplanted))
    assert len(cases)==32
    record=dict(schema="BKL046_SMP27_SMP30_WEIGHTED_KERNEL_TRANSFER_V1",pins=PINS,tile=TILE,
                velocityScenarioKmS=250, weights=weights["filter_air"].tolist(),
                smp27LineCounts=[{"file":r["file"],"lineCountRates":r["lineCountRates"]} for r in lines27],
                filterOnlyWeights=True, measureAbsolutePsf=False, cases=cases)
    with output.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(record,f,indent=2,allow_nan=False)
        f.write("\n")


if __name__=="__main__":
    main(*map(Path,sys.argv[1:]))
