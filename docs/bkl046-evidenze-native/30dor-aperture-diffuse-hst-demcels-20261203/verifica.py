"""Replay a fixed, equal-angular-area diffuse morphology comparison."""
from hashlib import file_digest,sha256
import json
from pathlib import Path
import sys

runtime, archive, muse, hst, decam, gaia, output = map(Path, sys.argv[1:])
sys.path.insert(0,str(runtime))
import numpy as np
from astropy.coordinates import SkyCoord
from astropy.io import fits
import astropy.units as u
from astropy.wcs import WCS


def json_pin(path, expected):
    value=path.read_bytes()
    assert sha256(value).hexdigest()==expected
    return json.loads(value)


def file_pin(folder, row, field):
    path=folder/row[field]
    assert path.stat().st_size==row["bytes"]
    with path.open("rb") as stream:
        assert file_digest(stream,"sha256").hexdigest()==row["sha256"]
    return path


protocol_sha="72260c3182adc5c477414001bbb95539fd086a1d662c098c445fd95dcc9638d3"
p=json_pin(archive/"protocollo.json",protocol_sha)
patches=json_pin(muse/"riscontro.json",p["museReportSha256"])["rows"]
stars=json_pin(gaia,p["gaiaSha256"])["data"]
gaia_coords=SkyCoord(ra=[row["ra"] for row in stars]*u.deg,dec=[row["dec"] for row in stars]*u.deg)
hst_rows=json_pin(hst/"ingressi.json",p["hstManifestSha256"])
decam_rows=json_pin(decam/"ingressi.json",p["decamManifestSha256"])["assets"]
assert len(patches)==6 and len(hst_rows)==4 and len(decam_rows)==2
step=p["gridArcsec"]
start,end=p["skyAnnulusArcsec"]
xx,yy=np.meshgrid(np.arange(-end,end+step/2,step),np.arange(-end,end+step/2,step))
radius=np.hypot(xx,yy).ravel()
within=radius<=end
radius=radius[within]
sky_coords=[]
star_clear=[]
for patch in patches:
    center=SkyCoord(ra=patch["ra"]*u.deg,dec=patch["dec"]*u.deg)
    points=SkyCoord(lon=xx.ravel()[within]*u.arcsec,lat=yy.ravel()[within]*u.arcsec,
                    frame=center.skyoffset_frame()).icrs
    near=gaia_coords[gaia_coords.separation(center)<(end+2)*u.arcsec]
    if len(near):
        _,sep,_=points.match_to_catalog_sky(near)
        star_clear.append(sep.arcsec>=p["gaiaExclusionArcsec"])
    else:
        star_clear.append(np.full(len(points),True))
    sky_coords.append(points)


def sample(wcs, image, mask, scale):
    output=[]
    for sky in sky_coords:
        x,y=wcs.world_to_pixel(sky)
        valid=np.isfinite(x)&np.isfinite(y)
        ix,iy=np.rint(np.where(valid,x,-1)).astype(int),np.rint(np.where(valid,y,-1)).astype(int)
        valid&=(ix>=0)&(iy>=0)&(ix<image.shape[1])&(iy<image.shape[0])
        if mask is not None:
            valid[valid]=mask[iy[valid],ix[valid]]==p["hstDqRequired"]
        data=np.full(len(sky),np.nan)
        data[valid]=image[iy[valid],ix[valid]]/scale
        output.append(data)
    return output


hst_values={}
for row in hst_rows:
    with fits.open(file_pin(hst,row,"file"),memmap=False) as hdus:
        sci=next(h for h in hdus if h.name=="SCI" and h.header["CCDCHIP"]==2)
        dq=hdus["DQ",sci.ver]
        assert dq.shape==sci.shape and sci.header["BUNIT"].strip().upper()=="ELECTRONS"
        hst_values[row["root"]]=sample(WCS(sci.header,hdus).celestial,sci.data,dq.data,hdus[0].header["EXPTIME"])

decam_values={}
for row in decam_rows:
    with fits.open(file_pin(decam,row,"name"),memmap=True) as hdus:
        decam_values[row["tile"]]=sample(WCS(hdus[0].header).celestial,hdus[0].data,None,1)

rows=[]
all_values={**hst_values,**decam_values}
for i,patch in enumerate(patches):
    common=star_clear[i].copy()
    for data in all_values.values():
        common&=np.isfinite(data[i])
    annulus=(radius>=start)&(radius<=end)
    for ra in p["radiiArcsec"]:
        aperture=radius<=ra
        signal_mask=common&aperture
        background_mask=common&annulus
        support=[float(signal_mask.sum()/aperture.sum()),float(background_mask.sum()/annulus.sum())]
        entry=dict(musePixel=patch["musePixel"],radiusArcsec=ra,
                   commonSignalFraction=support[0],commonAnnulusFraction=support[1])
        rows.append(entry)
        if min(support)<p["minimumCommonFraction"]:
            entry["state"]="INSUFFICIENT_COMMON_SUPPORT"
            continue
        net={label:float(np.mean(data[i][signal_mask])-np.median(data[i][background_mask]))
             for label,data in all_values.items()}
        hst_median=float(np.median([net[key] for key in hst_values]))
        entry.update(state="EVALUATED",backgroundSubtractedMean=net,
                     hstMedianNet=hst_median,hstVisitRange=max(net[key] for key in hst_values)-
                     min(net[key] for key in hst_values))
        decam_a,decam_b=list(decam_values)
        if min(net[decam_a],net[decam_b])>0:
            entry["decamTileRelativeDifference"]=(net[decam_b]-net[decam_a])/net[decam_a]
        if hst_median>0:
            entry["hstVisitRangeOverMedian"]=entry["hstVisitRange"]/hst_median

with output.open("x", encoding="utf-8", newline="\n") as stream:
    json.dump(dict(schema="BKL046_30DOR_MATCHED_DIFFUSE_APERTURES_DIAGNOSTIC_V1",
         protocolSha256=protocol_sha, rows=rows,
         evaluated=sum(row["state"]=="EVALUATED" for row in rows),
         roles=dict(hst="FLC surface-brightness proxy in electrons per second on matched angular grid",
                    decam="DeMCELS DN proxy after local annulus subtraction"),
         stellarPositionsFromCatalogEpoch=True, psfMatchingPerformed=False,
         absoluteCrossInstrumentPhotometryQualified=False, nativeExecutions=0),
         stream,sort_keys=True,indent=2,allow_nan=False)
    stream.write("\n")

