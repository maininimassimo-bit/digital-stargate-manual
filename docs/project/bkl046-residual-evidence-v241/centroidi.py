from csv import DictReader
from hashlib import sha256
import json
from pathlib import Path
import sys

root=Path(__file__).parent
prior=Path('O:/BKL046-WFC3-P330E-riferimenti-MAST-v1')
identity=sys.argv[3]
sys.path.insert(0,sys.argv[1])
from astropy import units as u
from astropy.coordinates import SkyCoord
from astropy.io import fits
from astropy.time import Time
from astropy.wcs import WCS
import numpy as np

policy_path=prior/'protocollo-centroidi.json'
assert sha256(policy_path.read_bytes()).hexdigest()=='1b4f8d779ce6cfcb8b32401c09320abb82cc80b7158d382f04cab70a7391e2d3'
policy=json.loads(policy_path.read_text(encoding='utf-8-sig'))
receipt=next(r for r in json.loads((root/'acquisizione.json').read_bytes()) if r['id']==identity)
image=root/(identity+'_flc.fits')
with image.open('rb') as f:
    from hashlib import file_digest
    assert file_digest(f,'sha256').hexdigest()==receipt['sha256'].lower()
raw=(prior/'gaia-campo-largo.tsv').read_bytes()
assert sha256(raw).hexdigest()=='542daa133467766223e5f04bd2e8d0ec19edd9615098dd3d41c1905f3418ee97'
assert b'I/355/gaiadr3' in raw and b'#ERROR' not in raw and b'overflow' not in raw.lower()
lines=[line for line in raw.decode('utf-8-sig').splitlines() if line and not line.startswith('#')]
rows=list(DictReader([lines[0],*lines[3:]],delimiter='\t'))
assert 9<len(rows)<501 and len({r['Source'] for r in rows})==len(rows)

def sample(sci,err,dq,x,y):
    radius=policy['SearchRadiusPix']
    pad=radius+max(policy['SkyRadiusPix'])+2
    xi,yi=round(x),round(y)
    ylo,yhi=yi-pad,yi+pad+1
    xlo,xhi=xi-pad,xi+pad+1
    pixels=sci[ylo:yhi,xlo:xhi].astype(float)
    noise=err[ylo:yhi,xlo:xhi].astype(float)
    good=(dq[ylo:yhi,xlo:xhi]==policy['IgnorePixelsWithDQ']) & np.isfinite(pixels) & np.isfinite(noise) & (noise>0)
    yy,xx=np.mgrid[ylo:yhi,xlo:xhi]
    search=good & (np.hypot(xx-x,yy-y)<=radius)
    if not np.any(search):
        return dict(status='NO_VALID_SEARCH_PIXEL')
    peak=np.unravel_index(np.argmax(np.where(search,pixels,-np.inf)),pixels.shape)
    xp,yp=xx[peak],yy[peak]
    dp=np.hypot(xx-xp,yy-yp)
    sky=good & (dp>=policy['SkyRadiusPix'][0]) & (dp<=policy['SkyRadiusPix'][1])
    aperture=dp<=policy['ApertureRadiusPix']
    if not np.all(good[aperture]) or np.count_nonzero(sky)<20:
        return dict(status='INCOMPLETE_DQ_SUPPORT')
    background=float(np.median(pixels[sky]))
    signal=pixels-background
    weights=np.maximum(signal[aperture],0)
    flux=float(np.sum(signal[aperture]))
    snr=flux/float(np.hypot.reduce(noise[aperture]))
    if snr<policy['MinSnr'] or signal[peak]<=0:
        return dict(status='LOW_SNR',snr=snr)
    if np.any(search & (dp>=3) & (signal>signal[peak]/2)):
        return dict(status='AMBIGUOUS_PEAK',snr=snr)
    observed=np.asarray([np.average(xx[aperture],weights=weights),np.average(yy[aperture],weights=weights)])
    offset=observed-np.asarray([x,y])
    if max(np.hypot(xp-x,yp-y),np.hypot(*offset))>=radius-1:
        return dict(status='SEARCH_EDGE',snr=snr)
    return dict(status='MEASURED',snr=snr,measuredXY=observed.tolist(),offsetXY=offset.tolist())

def evaluate(image):
    target=SkyCoord(247.8908140356*u.deg,30.14595286461*u.deg)
    measured=[]
    chips=[]
    with fits.open(image,memmap=True) as hd:
        hdr=hd[0].header
        assert str(hdr['ROOTNAME']).strip().lower()==identity
        assert str(hdr['DETECTOR']).strip()=='UVIS' and str(hdr['FILTER']).strip()=='F300X' and int(hdr['PROPOSID'])==15988
        epoch=Time((hdr['EXPSTART']+hdr['EXPEND'])/2,format='mjd',scale='utc').jyear
        for h in hd[1:]:
            if h.name!='SCI':
                continue
            v=h.header['EXTVER']
            nx,ny=h.header['NAXIS1'],h.header['NAXIS2']
            chip=h.header['CCDCHIP']
            wcs=WCS(h.header,hd)
            xt,yt=map(float,wcs.world_to_pixel(target))
            chips.append(dict(extver=v,chip=chip,shape=[nx,ny],targetXY=[xt,yt],targetInside=0<=xt<=nx-1 and 0<=yt<=ny-1))
            for g in rows:
                if g['Solved'].strip() not in ('31','95') or g['Dup'].strip()!='0' or not g['RUWE'].strip() or float(g['RUWE'])>policy['MaxRuwe']:
                    continue
                pos=SkyCoord(float(g['RA_ICRS'])*u.deg,float(g['DE_ICRS'])*u.deg)
                pos=pos.spherical_offsets_by(float(g['pmRA'])*(epoch-2016.0)*u.mas,float(g['pmDE'])*(epoch-2016.0)*u.mas)
                if target.separation(pos).arcsec<=policy['TargetExcludeArcsec']:
                    continue
                x,y=map(float,wcs.world_to_pixel(pos))
                edge=policy['EdgeGuardPixels']
                if not (edge<=x<=nx-1-edge and edge<=y<=ny-1-edge):
                    continue
                sample_result=sample(h.data,hd['ERR',v].data,hd['DQ',v].data,x,y)
                measured.append(dict(source=g['Source'].strip(),chip=chip,predictedXY=[x,y],gmag=float(g['Gmag']),**sample_result))
    return chips,measured

chips,measurements=evaluate(image)
leave_one_out=[]
for chip in chips:
    measured=[r for r in measurements if r['chip']==chip['chip'] and r['status']=='MEASURED']
    baseline=np.asarray([r['predictedXY'] for r in measured],dtype=float)
    if len(baseline)<policy['MinAffineAnchors']:
        leave_one_out.append(dict(chip=chip['chip'],measured=len(measured),status='INSUFFICIENT_ANCHORS'))
        continue
    design=np.column_stack((np.ones(len(baseline)),(baseline-baseline.mean(axis=0))/1000))
    observed=np.array([r['measuredXY'] for r in measured])
    errors=[]
    for i in range(len(design)):
        fit,_,rank,_=np.linalg.lstsq(np.delete(design,i,axis=0),np.delete(observed,i,axis=0),rcond=None)
        if rank==3:
            errors.append(float(np.linalg.norm(design[i]@fit-observed[i])))
    if len(errors)!=len(measured):
        leave_one_out.append(dict(chip=chip['chip'],measured=len(measured),status='RANK_DEFICIENT'))
    else:
        leave_one_out.append(dict(chip=chip['chip'],measured=len(measured),status='LOO_MEASURED',errorsPx=errors,medianPx=float(np.median(errors))))
report=dict(schema='BKL046_P330E_F300X_GAIA_CENTROID_V1',inputSha256=receipt['sha256'].lower(),gaiaSha256=sha256(raw).hexdigest(),centroidProtocolSha256=sha256(policy_path.read_bytes()).hexdigest(),gaiaRows=len(rows),chips=chips,measurements=measurements,affineLOO=leave_one_out,crossVisitTransferEstablished=False,scientificClosures=0)
output=Path(sys.argv[2])
with output.open('xb') as f:
    f.write((json.dumps(report,sort_keys=True,indent=2,allow_nan=False)+'\n').encode())
print(json.dumps({k:v for k,v in report.items() if k!='measurements'}))
