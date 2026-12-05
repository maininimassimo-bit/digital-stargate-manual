"""Produce two phase-specific Orion XDRZ pairs and verify the exact offline contrast."""
from ast import FunctionDef, parse
from contextlib import ExitStack
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import runpy
import sys
import textwrap
import warnings
import xml.etree.ElementTree as ET
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).parent.parent
BRIDGE = ROOT / "BKL046-Orion-Drizzle-riferimento-nativo-20261204"
PHASE = ROOT / "BKL046-Orion-Drizzle-registro-e-flusso-20261204"
RAW = ROOT / "BKL046-Orion-F658N-Drizzle-apertura-indipendente-20261204"
CHOICE = ROOT / "BKL046-Drizzle-fase-confronto-riferimenti-20261204/riscontro.json"
CODEC = ROOT / "BKL046-Orion-XDRZ-DQ-monocromatico-20261204/verifica.py"
SOURCE = "j8mf01euq"
ANCHOR = (1, 184, 1221)
RADIUS, PIXFRAC, SCALE = .25, .7, .05
PHASES = (0., .5)


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def digest(raw):
    return sha256(raw).hexdigest()


def read(path, pin):
    raw = path.read_bytes()
    need(digest(raw) == pin, "PIN:"+path.name)
    return raw


def module(path, pin):
    read(path, pin)
    return runpy.run_path(str(path))


def encoded(value):
    return (json.dumps(value,ensure_ascii=True,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()


def original_frame(base, former, original_measurements, source_index, np):
    from astropy.io import fits
    from astropy.wcs import WCS, FITSFixedWarning

    checked=base["checked"]
    with ExitStack() as stack, warnings.catch_warnings():
        warnings.filterwarnings("ignore",category=FITSFixedWarning)
        pams={c:stack.enter_context(fits.open(checked(
            ROOT/"BKL046-ACS-PAM-N11B-47Tuc-20261204"/f"wfc{c}_newpam.fits",pin),memmap=True))[0]
              for c,pin in base["PAM"].items()}
        hds={}
        wcss={}
        primary=original_measurements["roots"][0]
        for spec in source_index["files"]:
            name=spec["root"]
            if name in (primary,SOURCE):
                hds[name]=stack.enter_context(fits.open(checked(RAW/spec["file"],spec["sha256"]),
                        memmap=True,do_not_scale_image_data=True))
                wcss[name]={v:WCS(hds[name]["SCI",v].header,hds[name]).celestial for v in (1,2)}
        v,x,y=ANCHOR
        row=next(row for row in original_measurements["rows"]
                 if (row["anchorExtension"],row["x"],row["y"])==ANCHOR)
        primary_wcs=wcss[primary][v]
        anchor=primary_wcs.pixel_to_world(x,y)
        if "detectorRate" in row["exposures"][primary]:
            hd=hds[primary]
            anchor=former["stamp"](hd,v,primary_wcs,x,y,pams[hd["SCI",v].header["CCDCHIP"]],np)["center"]
        chip,px,py=former["locate"](wcss[SOURCE],anchor)
        hd=hds[SOURCE]
        return former["stamp"](hd,chip,wcss[SOURCE][chip],px,py,
                              pams[hd["SCI",chip].header["CCDCHIP"]],np)


def main():
    report=Path(sys.argv[1])
    need(len(sys.argv)==3,"OUTPUT_ARGUMENTS")
    archive=Path(sys.argv[2])
    selected=json.loads(read(CHOICE,"210c4783bef6065d62f551422aec602bc3e5a0ee2b198e4b4d95ef33a3247fa6"))
    pick=selected["comparisons"]["orion:f658n:leaveOneOut"]["bestPortable"]
    need(pick["source"]==SOURCE and tuple(pick["anchor"])==ANCHOR
         and pick["geometry"]==[RADIUS,PIXFRAC,SCALE],"FIXED_CASE")
    base=module(BRIDGE/"verifica.py","5208a92d5a4603ccc259b816850e73da4a243c35ee84989be2630378d6d9f95c")
    codec=module(CODEC,"53a47f6b8807b0b2bcd0db5e2ae9a948fd18aeb62d770f84988f06c91f9dc316")
    ref=json.loads(read(PHASE/"riscontro.json",selected["inputs"]["orion"][1]))
    asset=json.loads(read(BRIDGE/"piano-riferimento.json",codec["PLAN"]))
    original_measurements=json.loads(read(RAW/"riscontro.json",base["ORION_RESULT"]))
    source_index=json.loads(read(RAW/"ingressi.json",base["ORION_INPUT"]))
    former=module(RAW/"verifica.py",base["ORION_CODE"])
    helpers=module(ROOT/"BKL046-Orion-F658N-registrazione-LOO-20261204/verifica.py",
                   "a4126ea78c369fa0dcee14917a4083a71faf2f70f67b6de1342bf5c6dffba99e")
    engine=Path("O:/BKL046-Orion-Drizzle-runtime-registrazione-2.2.0")
    for name,pin in base["ENGINE"].items():
        base["checked"](engine/"drizzle"/name,pin)
    sys.path[:0]=["O:/BKL046-ACS-WFC-runtime-7.2.0",str(engine)]
    import numpy as np
    from drizzle.resample import Drizzle

    rows={r["phase"]:r for r in ref["rows"] if r["root"]==SOURCE and tuple(r["anchor"])==ANCHOR
          and r["radius"]==RADIUS and r["pixfrac"]==PIXFRAC and r["scale"]==SCALE
          and r["variant"]=="leaveOneOut"}
    need(set(rows)==set(PHASES) and all(r["complete"] for r in rows.values()),"EXACT_PHASE_PAIR")
    offset=np.array(rows[0.]["offsetArcsec"])
    np.testing.assert_array_equal(offset,rows[.5]["offsetArcsec"])
    index=next(r for r in asset["rows"] if r["root"]==SOURCE
               and tuple(r["anchor"+field] for field in ("Extension","X","Y"))==ANCHOR)
    source=ROOT/"BKL046-N11B-ACS-drizzle-flusso-apertura-fissa-20261204/verifica.py"
    source=read(source,base["BASE_CODE"]).decode()
    main=next(n for n in parse(source).body if isinstance(n,FunctionDef) and n.name=="main")
    yy,xx=np.mgrid[-27:28,-27:28]
    scope=dict(np=np,Drizzle=Drizzle,output_x=xx,output_y=yy,radii=(RADIUS,),
               subdivisions=(96,),nominal_area=SCALE**2)
    for node in main.body:
        if isinstance(node,FunctionDef) and node.name in ("coadd","geometry","integrate"):
            snippet=textwrap.dedent("".join(source.splitlines(keepends=True)[node.lineno-1:node.end_lineno]))
            exec(compile(snippet,"<pinned drizzle geometry>","exec"),scope)

    frame=original_frame(base,former,original_measurements,source_index,np)
    points=frame["points"]
    mask=np.where(frame["valid"],0,codec["REJECT"]).astype("uint8")
    need(int(np.count_nonzero(mask))==index["blockedDqSamples"],"DQ_CENSUS")
    affine,matrix,_=base["affine_fit"](points,np)
    np.testing.assert_allclose(matrix,index["inputToReference"],atol=1e-12,rtol=0)
    net=frame["net"]/frame["exposure"]
    denominator=helpers["rate"](frame,np.zeros(2),RADIUS,96,np)
    need(denominator>0,"DETECTOR_RATE")
    unit=index["encodingRatePerUnit"]
    pedestal=index["pedestal"]
    crop=(pedestal+net.astype(float)/unit).astype("float32")
    probe=np.where(frame["valid"],crop,.875).astype("float32")
    basename=f"ext{ANCHOR[0]}-{ANCHOR[1]}-{ANCHOR[2]}-{SOURCE}"
    base_archive=base["checked"](BRIDGE/"riferimento.zip",codec["ARCHIVE"])
    with ZipFile(base_archive) as source_package:
        quiet_raw=source_package.read(f"images/{basename}.xisf")
        probe_raw=source_package.read(f"controls/{basename}-dq-probe.xisf")
    np.testing.assert_array_equal(codec["decode_xisf"](quiet_raw,np),crop)
    np.testing.assert_array_equal(codec["decode_xisf"](probe_raw,np),probe)
    members={"quiet.xisf":quiet_raw,"dq-probe.xisf":probe_raw}
    sy,sx=np.mgrid[:33,:33]
    coords=np.stack([sx,sy,np.ones_like(sx)],axis=-1)
    coadd,geometry,integrate=(scope[key] for key in ("coadd","geometry","integrate"))
    outcomes=[]
    for phase in PHASES:
        grid=np.stack([(xx-phase)*SCALE,(yy-phase)*SCALE],axis=-1)
        geometry_for=lambda shift:geometry(grid-shift,np.broadcast_to([SCALE,0],grid.shape),
                        np.broadcast_to([0,SCALE],grid.shape))[RADIUS,96]
        fixed_area,shifted_area=geometry_for(offset),geometry_for(np.zeros(2))
        planes={}
        for mode,delta in (("fixed",np.zeros(2)),("registered",offset)):
            direct=matrix.copy()
            direct[:2,2]+=(np.array([phase,phase])*SCALE-delta)/SCALE
            inverse=np.linalg.inv(direct)
            np.testing.assert_allclose(inverse@direct,np.eye(3),atol=1e-12)
            for image in ("quiet","dq-probe"):
                path=f"phase-{int(phase*10)}-{mode}-{image}.xdrz"
                raw=codec["xml"](image+".xisf",inverse,mask)
                # Sidecars and their referenced images share the archive root.
                element=ET.fromstring(raw)
                need(element.find(codec["tag"]("SourceImage")).text==image+".xisf","IMAGE_LINK")
                np.testing.assert_array_equal(codec["decode_mask"](raw,np),mask)
                decoded=np.array(element.find(codec["tag"]("AlignmentMatrix")).text.split(","),dtype=float)
                decoded=decoded.reshape(3,3)
                np.testing.assert_array_equal(decoded,inverse)
                applied=(coords@np.linalg.inv(decoded).T)[...,:2]
                plane=(applied-np.array([16.+phase,16.+phase]))*SCALE
                np.testing.assert_allclose(plane,affine-delta,atol=1e-12,rtol=0)
                if image=="quiet":
                    planes[mode]=plane
                members[path]=raw

        def measure(samples,points,valid,area, pedestal=0.,unit=1.):
            image,weights=coadd([dict(science=samples,weights=valid.astype("float32"),
                                    sky=points,exposure=1.)],SCALE,PIXFRAC,"gaia",phase)
            value=integrate((image.astype(float)-pedestal)*unit,(weights>0)&np.isfinite(image),
                            np.full(image.shape,SCALE**2),area)
            need(value is not None,"APERTURE_PIXEL_SUPPORT")
            return value

        valid=mask==0
        def contrast(samples,left,right,valid,pedestal=0.,unit=1.):
            fixed=measure(samples,left,valid,fixed_area,pedestal,unit)
            registered=measure(samples,right,valid,shifted_area,pedestal,unit)
            return 100*(registered-fixed)/denominator

        frozen=rows[phase]["gridPhaseInteractionPp"]
        exact=contrast(net,points,points-offset,valid)
        approx=contrast(net,planes["fixed"],planes["registered"],valid)
        serialized=contrast(crop,planes["fixed"],planes["registered"],valid,pedestal,unit)
        rejected=contrast(probe,planes["fixed"],planes["registered"],valid,pedestal,unit)
        unshifted=contrast(crop,planes["fixed"],planes["fixed"],valid,pedestal,unit)
        need(abs(exact-frozen)<2e-5,"REFERENCE_REPLAY")
        need(abs(exact-approx)<.05 and abs(serialized-approx)<.005 and abs(rejected-serialized)<1e-8,
             "PORTABLE_EQUIVALENCE")
        need(abs(unshifted-serialized)>.10,"SHIFT_CONTROL_NOT_DISCRIMINATING")
        outcomes.append({"phase":phase,"exactWcsPp":exact,"affinePp":approx,
                         "serializedContrastPp":serialized,"maskedProbeContrastPp":rejected,
                         "omittedShiftContrastPp":unshifted})
    need(outcomes[0]["serializedContrastPp"]*outcomes[1]["serializedContrastPp"]<0,"PHASE_REVERSAL_LOST")
    result={"schema":"BKL046_ORION_F658N_TRANSLATED_XDRZ_V1","source":SOURCE,"anchor":ANCHOR,
            "pixelScaleArcsec":SCALE,"pixfrac":PIXFRAC,"apertureRadiusArcsec":RADIUS,
            "offsetArcsec":offset.tolist(),"ratePerXisfUnit":unit,"pedestal":pedestal,
            "detectorRateAreaNormalized":denominator,"maskedSamples":int(np.count_nonzero(mask)),
            "cases":outcomes,"nativeOrientationWitnessRequired":True,
            "nativeExecutions":0,"scientificClosures":0}
    members["piano-riferimento.json"]=encoded(result)
    members["manifest.json"]=encoded({name:{"sha256":digest(raw),"bytes":len(raw)}
                                      for name,raw in sorted(members.items())})
    buffer=BytesIO()
    with ZipFile(buffer,"w",compression=ZIP_DEFLATED) as z:
        for name,raw in sorted(members.items()):
            z.writestr(ZipInfo(name,date_time=(2026,12,4,0,0,0)),raw,compress_type=ZIP_DEFLATED)
    with archive.open("xb") as file:
        file.write(buffer.getvalue())
    zip_raw=archive.read_bytes()
    with ZipFile(BytesIO(zip_raw)) as z:
        need(z.namelist()==sorted(members) and all(z.read(path)==raw for path,raw in members.items()),
             "ARCHIVE_READBACK")
    result.update(packageSha256=digest(zip_raw),packageMembers=len(members))
    with report.open("xb") as out:
        out.write(encoded(result))
    print(json.dumps(result,sort_keys=True))


if __name__=="__main__":
    main()
