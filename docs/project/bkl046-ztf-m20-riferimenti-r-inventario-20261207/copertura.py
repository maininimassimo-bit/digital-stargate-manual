"""Check optical r-band footprint on the frozen M20 ZTF comparison."""
from contextlib import ExitStack
from hashlib import file_digest
import json
from pathlib import Path
import sys
import tempfile


PS1="BKL046-ZTF-M20-Riferimenti-r-Inventario-20261207"
PINS={
    "stack":"ada4c91f4811363ac05da033cfd5cff7aeb3b3cc11b4e30622cae87ac1ef88d1",
    "stack.mask":"4ea3eab8b6b8561fc93173f0532a0d70ebd549b762fcd39de138c53888aae871",
    "stack.wt":"e4cb8673f8e506239de2d8c4b25e0b4e25572f6ddf2c1c42c418b16866a16c2d",
}
DECAM={
    "BKL046-M20-DECam-trasferimento-r-v1/wide-M20-c4d_140730_235822_ori.fits":"60f8187ac183643612d2c8013c74b860b88e25b5ea98553a1e1990d186595cac",
    "BKL046-M20-DECam-trasferimento-r-v1/wide-M20-c4d_140731_001457_ori.fits":"1a283a295e386550dccd9ce42b2fe1a67e54dadb4e1c57753e83281b890070cd",
    "BKL046-M20-DECam-trasferimento-r-v1/wide-M20-c4d_140731_002553_ori.fits":"2689e330b31e1f526b59a0ada6e3fab23a1fa4bfa21b55dfdee13202bc5af7b7",
    "BKL046-M20-DECam-posa-breve-scientifica-v1/wide-c4d_140606_052442_ori.fits":"a85526d57fce11d4f2b76fe8620d0ceada979a61c96d9d4e5f7227d73bacbbea",
    "BKL046-M20-DECam-posa-breve-scientifica-v1/wide-c4d_140606_083605_ori.fits":"e0a5e687b6f88cb83144eba6b55cb0352b98d94498c87518ecaa8c6511028d36",
    "BKL046-M20-DECam-posa-breve-scientifica-v1/wide-dec050439.fits":"93ad8d1cce5529d3ed9e4d04441502c1f49e86dfce4ef77a10934b5990762cc6",
}


def need(ok,reason):
    if not ok:
        raise ValueError(reason)


def pinned(source,pin):
    with source.open("rb") as stream:
        actual=file_digest(stream,"sha256").hexdigest()
    need(actual==pin,"SOURCE_PIN:"+source.name)
    return source


def positions(np, wcs, sky, shape):
    x,y=wcs.world_to_pixel(sky)
    coords=np.stack((x,y),axis=-1)
    finite=np.isfinite(coords).all(axis=-1)
    indices=np.rint(np.where(finite[...,None],coords,0)).astype(int)
    ix,iy=indices[...,0],indices[...,1]
    inside=finite & (ix>=0) & (iy>=0) & (ix<shape[1]) & (iy<shape[0])
    return coords,inside,np.clip(ix,0,shape[1]-1),np.clip(iy,0,shape[0]-1)


def main(root,work):
    original=root/"BKL046-ZTF-Filamenti-Trasferimento-Morfologie-20261207"/"morfologie.py"
    source=pinned(original,"7e6d286cf6124da4d8bb00443478c1619005104b65c740820215f371902fb687")
    ops={"__name__":"m20_r_reference"}
    exec(compile(source.read_bytes(),str(source),"exec"),ops)
    names=(
        "BKL046-ZTF-Filamenti-Forma-Maschera-20261207/fonti",
        "BKL046-ZTF-Fondo-Guadagno-Notti-20261207",
        "BKL046-ACS-WFC-runtime-7.2.0",
        "BKL046-ZTF-Filamenti-Iniezione-Pixel-20261207",
        "BKL046-ZTF-Filamenti-Maschera-Da-Altre-Notti-20261207",
        "BKL046-ZTF-Filamenti-Campo-Indipendente-20261207",
        "BKL046-ZTF-Filamenti-Segnale-Spurio-Maschera-20261207",
    )
    paths=[root/name for name in names]
    optical=root/PS1
    listing=pinned(root/"BKL046-MARS-M20-PanSTARRS-indipendente-20261203/acquisizione.json",
                   "b13cb8660599c5e8ff1dfec22163d83c8d77f513a7e7de10414c9a98fff04a22")
    previous=json.loads(listing.read_bytes())
    with tempfile.TemporaryDirectory(dir=work,prefix="m20-r-") as directory, ExitStack() as stack:
        env=ops["helpers"](*paths,Path(directory))
        np,tools=env["np"],env["tools"]
        fits,wcs=tools["fits"],tools["WCS"]
        from astropy.coordinates import SkyCoord
        from astropy import units as u
        hdus={key:stack.enter_context(fits.open(pinned(optical/(key+".fits"),pin),memmap=False))[0]
              for key,pin in PINS.items()}
        image,mask,weight=(hdus[key].data for key in ("stack","stack.mask","stack.wt"))
        need(image.shape==mask.shape==weight.shape==(4600,4600),"PS1_IMAGE_SHAPE")
        projections={key:wcs(hdu.header).celestial for key,hdu in hdus.items()}
        metadata={key:{attr:hdu.header.get(attr) for attr in ("FILTER","FPA.FILTER","BUNIT","NAXIS1","NAXIS2")}
                  for key,hdu in hdus.items()}
        visits=env["load_field"](paths[0],"M20",tools["acquisition"])
        base=env["env"]["baseline"]["fields"]["M20"]
        tools["protocol"]["cellPx"]=16
        x,y,common,_,_=tools["maps"](visits)
        need(len(common)==1576 and [row[0] for row in visits]==base["nightIds"],"ZTF_GRID_SCOPE")
        xs,ys=x[common],y[common]
        xv,yv=np.meshgrid(np.array([-6,-3,0,3,6]),np.array([-6,-3,0,3,6]))
        anchor=visits[0][1]
        sky=anchor.pixel_to_world(xs[:,None]+xv.ravel(),ys[:,None]+yv.ravel())
        coords,inside,ix,iy=positions(np,projections["stack"],sky,image.shape)
        for key in ("stack.mask","stack.wt"):
            other,valid,_,_=positions(np,projections[key],sky,image.shape)
            need(np.array_equal(inside,valid) and
                 float(np.max(np.abs(coords[inside]-other[inside])))<1e-4,"PS1_WCS_ALIGNMENT:"+key)
        finite=inside & np.isfinite(image[iy,ix]) & np.isfinite(weight[iy,ix]) & (weight[iy,ix]>0)
        full_pin="3e18b2d98e4a132e9953f38a4f494d5a37537e702078ecbbe120f7e7e48f5c09"
        full=stack.enter_context(fits.open(pinned(optical/"stack.mask-original.fits",full_pin),memmap=False))
        masks=[row for row in full if row.data is not None and row.header.get("NAXIS")==2]
        need(len(masks)==1 and masks[0].data.dtype.kind=="u" and masks[0].data.dtype.itemsize==2,
             "ARCHIVAL_MASK_TYPE")
        full_map=masks[0].data
        _,full_inside,mx,my=positions(np,wcs(masks[0].header).celestial,sky,full_map.shape)
        full_flags=full_map[my,mx]
        cut_mask=mask[iy,ix]
        paired=inside & full_inside & np.isfinite(cut_mask)
        need(paired.any() and full_inside.any(),"ARCHIVAL_MASK_FOOTPRINT")
        blank=inside & full_inside & ~np.isfinite(cut_mask)
        need(blank.any(),"CUTOUT_MISSING_MASK_PRESENT")
        mask_diagnostics=dict(archivalMaskSha256=full_pin,pairedFiniteCutoutFlags=int(paired.sum()),
                              explicitCutoutFlagsMatched=int(np.count_nonzero(cut_mask[paired]==full_flags[paired])),
                              cutoutNaNOnOriginalFootprint=int(blank.sum()),
                              cutoutNaNWithOriginalZero=int(np.count_nonzero(blank & (full_flags==0))))
        clean=finite & full_inside & (full_flags==0)
        coverage={}
        center=anchor.pixel_to_world(448,416)
        for key,row in base["cases"].items():
            width=int(key.split("/")[-1].removesuffix("px"))
            in_case=tools["filament"](xs,ys,row["centerXY"],width)>=np.exp(-2.)
            coverage[key]=dict(ztfCells=int(in_case.sum()),all25WithinPS1=int((in_case & inside.all(axis=1)).sum()),
                all25FinitePositiveWeight=int((in_case & finite.all(axis=1)).sum()),
                cleanAtLeast20of25=int((in_case & (clean.sum(axis=1)>=20)).sum()),
                cleanAll25=int((in_case & clean.all(axis=1)).sum()))
        old_distance={label:float(center.separation(SkyCoord(*value,unit=u.deg)).deg)
                      for label,value in previous["positions"].items()}
        decam={}
        ztf=anchor.pixel_to_world(xs,ys)
        for relative,pin in DECAM.items():
            source=pinned(root/relative,pin)
            with fits.open(source,memmap=True) as images:
                chosen=[row.header for row in images if row.header.get("NAXIS")==2 and "CTYPE1" in row.header]
                need(len(chosen)==1,"DECAM_HDU_ROSTER")
                found=chosen[0]
                _,valid,_,_=positions(np,wcs(found).celestial,ztf,(found["NAXIS2"],found["NAXIS1"]))
                decam[source.name]=dict(ccd=found.get("DETPOS"),filter=found.get("FILTER"),cells=int(valid.sum()),
                                       sha256=pin)
    return dict(schema="BKL046_M20_OPTICAL_R_REFERENCE_FOOTPRINT_V1",ps1Skycell="0775.080",
                ps1Assets=PINS,ps1Headers=metadata,oldPs1CenterSeparationDegrees=old_distance,
                ztfGridPixels=16,subsamplesPerCell=25,coverage=coverage,archivedDECam=decam,
                maskDiagnostics=mask_diagnostics,
                photometricTransferQualified=False,nativeExecutions=0,scientificClosures=0)


if __name__=="__main__":
    report=main(Path(sys.argv[1]),Path(sys.argv[2]))
    with Path(sys.argv[3]).open("xb") as stream:
        stream.write((json.dumps(report,indent=2,sort_keys=True,allow_nan=False)+"\n").encode())
    print(json.dumps({key:report[key] for key in ("ps1Headers","coverage","oldPs1CenterSeparationDegrees","archivedDECam")}))
