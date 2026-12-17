from ast import FunctionDef, parse
from contextlib import ExitStack
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys
import textwrap
import warnings

HERE=Path(__file__).parent
ROOT=HERE.parent
PAIRS=ROOT/"BKL046-Orion-F658N-registrazione-LOO-20261204"
RAW=ROOT/"BKL046-Orion-F658N-Drizzle-apertura-indipendente-20261204"
BASE=ROOT/"BKL046-Orion-Drizzle-riferimento-nativo-20261204"
CONFIG=[(r,p,s,f) for r,p in ((.1,1.),(.25,.7)) for s in (.05,.025) for f in (0.,.5)]
PIN_BASE="5208a92d5a4603ccc259b816850e73da4a243c35ee84989be2630378d6d9f95c"
PIN_LOO="4da4ff34d6b828b11ce3b82eba37acd495178c6abca3fe4349d59908102514e7"
RUNTIME=Path("O:/BKL046-ACS-WFC-runtime-7.2.0")
ENGINE=Path("O:/BKL046-Orion-Drizzle-runtime-registrazione-2.2.0")


def need(condition,message):
    if not condition:
        raise ValueError(message)


def encode(row):
    return (json.dumps(row,indent=2,sort_keys=True,allow_nan=False)+"\n").encode()


def stable(path,data):
    if path.exists():
        need(path.read_bytes()==data,"FILE_CHANGED:"+path.name)
    else:
        with path.open("xb") as file:
            file.write(data)
    return sha256(data).hexdigest()


def main():
    report=Path(sys.argv[1])
    need(sha256((BASE/"verifica.py").read_bytes()).hexdigest()==PIN_BASE,"BRIDGE_PIN")
    bridge=runpy.run_path(str(BASE/"verifica.py"))
    checked=bridge["checked"]
    loo=json.loads(checked(PAIRS/"riscontro-coordinate.json",PIN_LOO).read_bytes())
    prior=json.loads(checked(RAW/"riscontro.json",bridge["ORION_RESULT"]).read_bytes())
    former=runpy.run_path(str(checked(RAW/"verifica.py",bridge["ORION_CODE"])))
    inputs=json.loads(checked(RAW/"ingressi.json",bridge["ORION_INPUT"]).read_bytes())
    for name,pin in bridge["ENGINE"].items():
        checked(ENGINE/"drizzle"/name,pin)
    rule={"inputSha256":bridge["ORION_INPUT"],"originalMeasurementSha256":bridge["ORION_RESULT"],
          "registrationSha256":PIN_LOO,"configurations":CONFIG,"subdivisions":[48,96],
          "variants":["measured","nominalWcs","leaveOneOut"],
          "cohort":[dict(field=k,roots=v["roots"],sourceAnchors=[
              [r["anchorExtension"],r["anchorX"],r["anchorY"]] for r in v["rows"]])
              for k,v in sorted(loo["pairs"].items())],
          "fixedGridMovesApertureOnly":True,"translatedGridMovesPixmap":True,
          "includeAllSupportFailures":True,"usesSameSelection":True}
    pin=stable(HERE/"protocollo.json",encode(rule))
    sys.path[:0]=[str(RUNTIME),str(ENGINE)]
    import numpy as np
    from astropy import units as u
    from astropy.coordinates import SkyCoord
    from astropy.io import fits
    from astropy.wcs import WCS,FITSFixedWarning
    from drizzle.resample import Drizzle
    helpers=runpy.run_path(str(PAIRS/"verifica.py"))
    distance=helpers["coordinate_delta"]
    direct=helpers["rate"]
    source=checked(ROOT/"BKL046-N11B-ACS-drizzle-flusso-apertura-fissa-20261204/verifica.py",
                   bridge["BASE_CODE"]).read_text(encoding="utf-8")
    main_fun=next(node for node in parse(source).body if isinstance(node,FunctionDef) and node.name=="main")
    output_y,output_x=np.mgrid[-27:28,-27:28]
    scope=dict(np=np,Drizzle=Drizzle,output_x=output_x,output_y=output_y,radii=(.10,.25),
               subdivisions=(48,96),nominal_area=.05**2)
    for node in main_fun.body:
        if isinstance(node,FunctionDef) and node.name in ("coadd","geometry","integrate"):
            code=textwrap.dedent("".join(source.splitlines(keepends=True)[node.lineno-1:node.end_lineno]))
            exec(compile(code,"<fixed offline geometry>", "exec"),scope)
    coadd,geometry,integrate=(scope[key] for key in ("coadd","geometry","integrate"))
    xy={(s,f):np.stack([(output_x-f)*s,(output_y-f)*s],axis=-1) for _,_,s,f in CONFIG}
    aperture=lambda xy,s: geometry(xy,np.broadcast_to([s,0],xy.shape),np.broadcast_to([0,s],xy.shape))
    normal={(s,f):aperture(grid,s) for (s,f),grid in xy.items()}
    old_rows={(r["anchorExtension"],r["x"],r["y"]):r for r in prior["rows"]}
    observed=[]
    primary=prior["roots"][0]
    with ExitStack() as stack,warnings.catch_warnings():
        warnings.filterwarnings("ignore",category=FITSFixedWarning)
        pams={c:stack.enter_context(fits.open(checked(
            ROOT/"BKL046-ACS-PAM-N11B-47Tuc-20261204"/f"wfc{c}_newpam.fits",p),memmap=True))[0]
              for c,p in bridge["PAM"].items()}
        hds={}
        wcss={}
        for spec in inputs["files"]:
            root=spec["root"]
            hd=stack.enter_context(fits.open(checked(RAW/spec["file"],spec["sha256"]),
                                              memmap=True,do_not_scale_image_data=True))
            hds[root]=hd
            wcss[root]={v:WCS(hd["SCI",v].header,hd).celestial for v in (1,2)}
        for label,pair in sorted(loo["pairs"].items()):
            later=pair["roots"][1]
            for item in pair["rows"]:
                v,x,y=(item[key] for key in ("anchorExtension","anchorX","anchorY"))
                old=old_rows[v,x,y]
                need(old[label+"Status"]=="ELIGIBLE","COHORT_CHANGED")
                anchor=wcss[primary][v].pixel_to_world(x,y)
                if "detectorRate" in old["exposures"][primary]:
                    anchor=former["stamp"](hds[primary],v,wcss[primary][v],x,y,
                                            pams[hds[primary]["SCI",v].header["CCDCHIP"]],np)["center"]
                loc,px,py=former["locate"](wcss[later],anchor)
                frame=former["stamp"](hds[later],loc,wcss[later][loc],px,py,
                                      pams[hds[later]["SCI",loc].header["CCDCHIP"]],np)
                measured=frame["center"]
                np.testing.assert_allclose([measured.ra.deg,measured.dec.deg],
                                           item["positionLaterNativeDeg"],rtol=0,atol=1e-10)
                earlier=SkyCoord(*item["positionEarlierNativeDeg"],unit="deg",
                                 frame=measured.frame.replicate_without_data())
                guided=earlier.spherical_offsets_by(*(np.array(item["leaveOneOutCorrectionArcsec"])*u.arcsec))
                offsets={"nominalWcs":distance(measured,earlier,np),"leaveOneOut":distance(measured,guided,np)}
                np.testing.assert_allclose([np.linalg.norm(v) for v in offsets.values()],
                                           [item["nominalErrorArcsec"],item["leaveOneOutErrorArcsec"]],rtol=0,atol=1e-8)
                for r,p,s,f in CONFIG:
                    def raster(offset):
                        return coadd([dict(science=frame["net"]/frame["exposure"],
                                           weights=frame["valid"].astype("float32"),
                                           sky=frame["points"]-offset,exposure=1.)],s,p,"gaia",f)
                    actual,weights=raster(np.zeros(2))
                    area=np.full(actual.shape,s*s)
                    integrate_rate=lambda im,w,geom: integrate(im,(w>0)&np.isfinite(im),area,geom)
                    dr0={n:integrate_rate(actual,weights,normal[s,f][r,n]) for n in (48,96)}
                    det0=direct(frame,np.zeros(2),r,96,np)
                    baseline=old["exposures"][later]
                    index=former["RADII"].index(r)
                    input_rate=baseline["detectorRate"][index]
                    np.testing.assert_allclose(100*(dr0[48]/input_rate-1),
                                              baseline["changePercent"][former["CONFIG"].index((s,p,f))][index],
                                              rtol=0,atol=2e-5)
                    for name,offset in offsets.items():
                        fixed=aperture(xy[s,f]-offset,s)
                        shifted,shifted_w=raster(offset)
                        det=direct(frame,offset,r,96,np)
                        reference=next(z for z in item["aperture"] if z["radiusArcsec"]==r)
                        expected=reference["nominalChangePercent" if name=="nominalWcs" else "registeredChangePercent"]
                        if det is not None:
                            np.testing.assert_allclose(100*(det/det0-1),expected,rtol=0,atol=3e-5)
                        same={n:integrate_rate(actual,weights,fixed[r,n]) for n in (48,96)}
                        grid={n:integrate_rate(shifted,shifted_w,normal[s,f][r,n]) for n in (48,96)}
                        valid=all(q is not None for q in (*same.values(),*grid.values(),det))
                        observed.append(dict(pair=label,anchor=[v,x,y],root=later,radius=r,pixfrac=p,scale=s,
                            phase=f,variant=name,offsetArcsec=offset.tolist(),complete=valid,
                            detectorChangePp=100*(det/det0-1) if det is not None else None,
                            fixedGridChangePp=100*(same[96]-dr0[96])/det0 if valid else None,
                            translationGridChangePp=100*(grid[96]-dr0[96])/det0 if valid else None,
                            gridPhaseInteractionPp=100*(grid[96]-same[96])/det0 if valid else None,
                            quadratureCheckPp=100*max(abs((same[48]-dr0[48])-(same[96]-dr0[96])),
                                abs((grid[48]-dr0[48])-(grid[96]-dr0[96])))/det0 if valid else None,
                            support=dict(detector=det is not None,fixedGrid48=same[48] is not None,
                                fixedGrid96=same[96] is not None,translated48=grid[48] is not None,
                                translated96=grid[96] is not None)))
    need(len(observed)==352,"COHORT_COUNT")
    outcome=dict(schema="BKL046_ORION_DRIZZLE_REGISTRATION_PHOTOMETRY_V1",planSha256=pin,
                 rows=observed,nativeExecutions=0,scientificClosures=0)
    print(stable(report,encode(outcome)))


if __name__=="__main__":
    main()