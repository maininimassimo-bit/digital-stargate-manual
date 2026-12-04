"""Read independent MAST mosaics at the matched control and its companion."""
from hashlib import sha256
from pathlib import Path
import io
import json
import sys
import urllib.request

HERE=Path(__file__).parent
BASE=HERE.parent
DEEP=Path("O:/BKL046-ACS11677-DEEP47TUC-v1")
I=BASE/"BKL046-Deep47Tuc-controprova-F814W-20261204"
FORMATS={
    "F606W":(DEEP/"drz-primary-header.fits", "098cdd4cb10134690dd3f180012536dde71b02b2f501cf9bd4bc43818563f784",
             '"1a1a0440-4f7152a3f2d80"',437912640, (5900,6120), (2490,2770), (0.,0.)),
    "F814W":(I/"f814w-primary-header.fits", "00ad513ba45da7bfbc47a0ec02d5c2ae9ece61a91fcdb7f44f681bae64621b8a",
             '"18fb2440-4f7152a7c3680"',419112000, (5890,6110), (2050,2325), (-443.4,-7.54)),
}

RASTER_PINS={
    "F606W":"7d0ee20e1d4cac04f70d5d21f1d3b869f9a0e20f6e21f7a842eadaa3e822a4d1",
    "F814W":"dac62d21c668ecaad7b065c15b4d248269dcba454242c980fc0feffad4607a05",
}

def sha(raw):
    return sha256(raw).hexdigest()

def verified(path,digest):
    raw=path.read_bytes()
    if sha(raw)!=digest:
        raise ValueError(f"Pin differs: {path.name}")
    return raw

def fetch(url, first,last,tag,total):
    headers={"Range":f"bytes={first}-{last}","If-Match":tag,"Accept-Encoding":"identity"}
    target=url+f"?dsg-range={first}-{last}"
    with urllib.request.urlopen(urllib.request.Request(target,headers=headers),timeout=45) as response:
        if (response.status!=206 or response.headers["ETag"]!=tag or
                response.headers["Content-Range"]!=f"bytes {first}-{last}/{total}"):
            raise ValueError("Unexpected MAST byte range")
        body=response.read(last-first+2)
    if len(body)!=last-first+1:
        raise ValueError("Truncated MAST byte range")
    return body

def main():
    report=Path(sys.argv[1])
    live="fetch" in sys.argv[2:]
    sys.path[0:0]=[str(BASE/"BKL046-F656N-NGC6440-pairability-20261204"/"runtime-scipy"),
                   "O:/BKL046-ACS-WFC-runtime-7.2.0"]
    import numpy as np
    from astropy.io.fits import Header
    from scipy.ndimage import gaussian_filter,maximum_filter
    catalogue=np.loadtxt(io.BytesIO(verified(DEEP/"catalog.txt",
                                           "bcedbc057f9fc1a1dd0fb6d7c02a80a48c04ece8be041ef2ef90748f78d7a943")),comments="#")
    rows=json.loads(verified(HERE/"riscontro.json","e104bdd07da30a5b8feb590902411896b92d569c903e124cae32fd110d3e5f1e"))["records"]
    ids=[row["nearest"][0]["id"] for row in rows]
    if ids!=[5001261,497093,497093,497093] or any(row["numberWithinRadius"]!=1 for row in rows):
        raise ValueError("Catalogue binding changed")
    result={}
    for band,(header_file,pin,tag,total,yr,xr,offset) in FORMATS.items():
        raw=verified(header_file,pin)
        header=Header.fromstring(raw.decode("ascii"),sep="")
        if header["BITPIX"]!=-32 or header["PROPOSID"]!=11677 or band not in (header["FILTER1"],header["FILTER2"]):
            raise ValueError("Mosaic identity differs")
        width=header["NAXIS1"]
        first,last=len(raw)+yr[0]*width*4,len(raw)+yr[1]*width*4-1
        url=f"https://archive.stsci.edu/pub/hlsp/deep47tuc/hlsp_deep47tuc_hst_acs_47tuc_{band.lower()}_v1_drz.fits"
        saved=HERE/f"{band.lower()}-{yr[0]}-{yr[1]}-strip.bin"
        if live:
            fresh=fetch(url,first,last,tag,total)
            if sha(fresh) != RASTER_PINS[band]:
                raise ValueError("Remote mosaic fingerprint changed")
            if saved.exists():
                if fresh!=saved.read_bytes():
                    raise ValueError("Stored mosaic bytes differ from MAST")
            else:
                with saved.open("xb") as target:
                    target.write(fresh)
        body=verified(saved,RASTER_PINS[band])
        if len(body)!=last-first+1:
            raise ValueError("Stored mosaic range differs")
        image=np.frombuffer(body,">f4").reshape(yr[1]-yr[0],width)[:,xr[0]:xr[1]].astype(float)
        peaks=gaussian_filter(image,1)-gaussian_filter(image,4)
        y,x=np.nonzero(np.isfinite(peaks)&(peaks==maximum_filter(peaks,5)))
        maxima=np.column_stack((x,y))
        origin=np.asarray([xr[0],yr[0]])
        points=catalogue[:,1:3]-1+offset-origin
        valid=np.all((points>10)&(points<np.array(image.shape[::-1])-10),axis=1)&(catalogue[:,3]<24)
        reference_peaks=[]
        for point in points[valid&~np.isin(catalogue[:,0],ids)]:
            distances=np.linalg.norm(maxima-point,axis=1)
            index=distances.argmin()
            if distances[index]<=2.0:
                reference_peaks.append(distances[index])
        if len(reference_peaks)<5:
            raise ValueError(f"{band}: only {len(reference_peaks)} local astrometric checks from {int(valid.sum())-2} eligible stars")
        members=[]
        for object_id in ids[:2]:
            [point]=points[catalogue[:,0]==object_id]
            distances=np.linalg.norm(maxima-point,axis=1)
            index=distances.argmin()
            xx,yy=maxima[index]
            patch=peaks[yy-5:yy+6,xx-5:xx+6]
            if patch.shape!=(11,11) or not np.isfinite(patch).all():
                raise ValueError("Object footprint outside raster")
            members.append(dict(catalogueId=object_id,distancePixels=float(distances[index]),
                                peakPixel=(maxima[index]+origin).tolist(),
                                peakFilteredContrast=float(peaks[yy,xx])))
        result[band]=dict(url=url,etag=tag,byteRange=[first,last],sha256=sha(body),
                          controlCatalogueStars=int(valid.sum())-2,checkStarsWithin2Pixels=len(reference_peaks),
                          matchedStarMedianDistancePixels=float(np.median(reference_peaks)), members=members)
    payload=dict(schema="BKL046_GO9433_CONTROL_567_DEEP_PIXELS_V1", results=result,
                 catalogueAssociationRadiusArcsec=.15,falseSplitRateQualified=False,
                 nativeExecutions=0,scientificClosures=0)
    with report.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(payload,out,sort_keys=True,allow_nan=False,indent=2)
        out.write("\n")
    print(json.dumps(result))

if __name__=="__main__":
    main()
