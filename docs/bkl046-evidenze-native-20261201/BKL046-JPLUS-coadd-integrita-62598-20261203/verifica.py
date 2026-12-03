from hashlib import file_digest, sha256
from io import BytesIO
import json
from pathlib import Path
import sys


COADDS = {
    "acquisizione.json":"e4b56a63b0615aa2f7984b4ec3f65e37b2578c9ab4f5b991b26cd54380256a5d",
    "acquisizione-ottico.json":"cdb52c21dce0d960d801ee20ceba7696a87d41c2390a0034b798802730f09a83",
    "acquisizione-pesi.json":"043587abb38ec38e53ef7ac5e891af888e1b0deff74021d50ddf4b7e6c0a2029",
}
CUTOUTS = "c17cbafd74f603a06b41c50dd577ebaf55d3bfdd0bd93ddee16c8f3d81534507"


def pin(path, expected):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=expected:raise ValueError(f"Frozen file differs: {path.name}")
    return raw


def verify_grid(np, WCS, cut_header, full_header, shape):
    y,x=shape
    grid=np.array([[0,0],[x-1,0],[0,y-1],[x-1,y-1],[x//2,y//2]])
    back=WCS(full_header).celestial.all_world2pix(WCS(cut_header).celestial.all_pix2world(grid,0),0)
    expected=np.array([full_header[key]-cut_header[key] for key in ("CRPIX1","CRPIX2")])
    origin=np.rint(expected).astype(int)
    residual=np.max(np.abs(back-grid-origin))
    if not np.all(np.isfinite(back)) or residual>1e-4:
        raise ValueError("Cutout is not an integer translation on original pixel grid")
    return int(origin[0]),int(origin[1]),float(residual)


def check(np, fits, WCS, root, source, crop_root, crops):
    kind=source.get("kind","science")
    coadd=root/source["filename"]
    with coadd.open("rb") as stream:
        if file_digest(stream,"sha256").hexdigest()!=source["sha256"] or coadd.stat().st_size!=source["bytes"]:
            raise ValueError("Full image SHA or size differs")
    with fits.open(coadd,disable_image_compression=True) as hdus:
        integrity=[dict(hdu=x.name,checksum=x.verify_checksum(),datasum=x.verify_datasum()) for x in hdus]
        if len(integrity)!=2 or not all(row["checksum"]==1 and row["datasum"]==1 for row in integrity):
            raise ValueError("Original compressed FITS integrity failed")
        embedded={name:hdus[1].header[key] for name,key in (("CHECKSUM","ZHECKSUM"),("DATASUM","ZDATASUM"))} if kind=="science" else {}
    with fits.open(coadd) as opened:
        image=opened[1]
        if image.shape!=(9500,9500) or image.header["FILTER"]!=source["band"] or image.header["OBJECT"]!="J-PLUS-00579":
            raise ValueError("Original image identity differs")
        cases=[]
        for crop in crops:
            raw=pin(crop_root/crop["filename"],crop["sha256"])
            with fits.open(BytesIO(raw)) as cut:
                target=cut[0]
                header=target.header
                if header["OBJECT"]!=image.header["OBJECT"] or header["FILTER"]!=image.header["FILTER"]:
                    raise ValueError("Cutout identity differs")
                if any(str(header[key]).strip()!=str(value).strip() for key,value in embedded.items()):
                    raise ValueError("Expected inherited full-frame CHECKSUM and DATASUM")
                if kind=="weight" and any(key in header for key in ("CHECKSUM","DATASUM")):
                    raise ValueError("Unexpected checksum cards on weight cutout")
                x,y,residual=verify_grid(np,WCS,header,image.header,target.shape)
                dy,dx=target.shape
                if not (0<=x<=image.shape[1]-dx and 0<=y<=image.shape[0]-dy):
                    raise ValueError("Out-of-range cutout")
                expected=np.ascontiguousarray(image.section[y:y+dy,x:x+dx],dtype=np.float32)
                actual=np.ascontiguousarray(target.data,dtype=np.float32)
                different=np.count_nonzero(expected.view(np.uint32)!=actual.view(np.uint32))
                if different:
                    raise ValueError(f"Cutout differs in {different} pixels")
                cases.append(dict(nativeRow=crop["nativeRow"],cropSha256=crop["sha256"],originZeroBased=[x,y],
                                  wcsResidualPixels=residual,pixelsCompared=int(expected.size),differentPixels=int(different),
                                  derivedHeaderChecksum=target.verify_checksum(),derivedHeaderDatasum=target.verify_datasum(),
                                  carriesOriginalCards=bool(embedded)))
    return dict(kind=kind,band=source["band"],archiveSha256=source["sha256"],originalCompressedHdus=integrity,cases=cases)


def main():
    root,crop_root,packages=map(Path,sys.argv[1:])
    sys.path.insert(0,str(packages))
    import numpy as np
    from astropy.io import fits
    from astropy.wcs import WCS
    sources=[r for name,digest in COADDS.items() for r in json.loads(pin(root/name,digest))["files"]]
    crops=json.loads(pin(crop_root/"manifest.json",CUTOUTS))["files"]
    if {r["band"] for r in sources}!={"J0378","J0395","gSDSS","rSDSS"} or len(crops)!=16 or len(sources)!=8:
        raise ValueError("Incomplete input inventory")
    rows=[check(np,fits,WCS,root,source,crop_root,[r for r in crops if (r["band"],r["kind"])==(source["band"],source.get("kind","science"))]) for source in sources]
    if sum(len(r["cases"]) for r in rows)!=16:
        raise ValueError("Expected all sixteen science and weight images")
    print(json.dumps(dict(schema="BKL046_JPLUS_CUTOUT_PIXEL_ROUNDTRIP_V1",cutoutManifestSha256=CUTOUTS,
                          coaddManifestsSha256=COADDS,rows=rows,weightMapsRevalidated=True,
                          scientificClosures=0),indent=2,allow_nan=False))


if __name__=="__main__":
    main()
