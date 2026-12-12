import hashlib
from html import unescape
import json
from pathlib import Path
import re
import sys
import warnings

from astropy.io import fits
from astropy.time import Time
from astropy.wcs import FITSFixedWarning, WCS
import numpy as np


GAIA = (77.16855186683,-68.76546284541,1.604,-.735)


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()


def checked(directory, name, pin):
    path=directory/name
    if digest(path)!=pin:
        raise ValueError(f"{name}: digest differs")
    return path


def pivots(path):
    text=path.read_text(encoding="utf-8")
    tables={}
    for table in re.findall(r"<table\b.*?</table>",text,re.I|re.S):
        head=re.search(r'<th scope="col">UVIS ([12])</th>',table)
        if not head or "PHOTPLAM" not in table:
            continue
        chip=int(head.group(1))
        assert chip not in tables
        data={}
        for row in re.findall(r"<tr\b.*?</tr>",table,re.I|re.S):
            cols=[unescape(re.sub(r"<[^>]*>","",cell)).strip()
                  for cell in re.findall(r"<td\b[^>]*>(.*?)</td>",row,re.I|re.S)]
            if cols and re.fullmatch(r"F[A-Z0-9]+",cols[0]):
                data[cols[0]]=float(cols[1])
        tables[chip]=data
    assert set(tables)=={1,2}
    return tables


def aperture(stamp, noise, valid, x, y, center, radius, annulus):
    radial=np.hypot(x-center[0],y-center[1])
    core=radial<=radius
    sky=(radial>=annulus[0])&(radial<=annulus[1])
    if not np.any(core):
        raise ValueError("Empty aperture")
    row=dict(radiusPixel=radius,corePixels=int(core.sum()),invalidCorePixels=int((core&~valid).sum()),
             skyValidPixels=int((sky&valid).sum()),skyPixels=int(sky.sum()))
    if row["invalidCorePixels"] or row["skyValidPixels"]<.75*row["skyPixels"]:
        return row
    background=float(np.median(stamp[sky&valid]))
    sigma_sky=1.253*np.median(noise[sky&valid])/np.sqrt(row["skyValidPixels"])
    var=float(np.sum(noise[core]**2)+(row["corePixels"]*sigma_sky)**2)
    row.update(netElectrons=float(np.sum(stamp[core]-background)),sigmaDiagonalElectrons=float(np.sqrt(var)))
    return row


def inspect(directory, record, plan, calibration):
    path=checked(directory,record["file"],record["sha256"])
    assert path.stat().st_size==record["size"]
    with fits.open(path,memmap=False) as ff:
        primary=ff[0].header
        band=record["band"]
        assert primary["FILTER"]==band and primary["PROPOSID"]==plan["program"]
        sci,=[r for r in ff if r.name=="SCI"]
        hdr=sci.header
        assert hdr["BUNIT"].strip()=="ELECTRONS"
        year=Time((primary["EXPSTART"]+primary["EXPEND"])/2,format="mjd",scale="utc").jyear
        a,b,pm_ra,pm_dec=GAIA
        sky=[a+pm_ra*(year-2016)/(3_600_000*np.cos(np.deg2rad(b))),b+pm_dec*(year-2016)/3_600_000]
        pos=WCS(hdr,fobj=ff).all_world2pix([sky],0)[0]
        xx,yy=map(round,pos)
        bounds=np.s_[yy-19:yy+20,xx-19:xx+20]
        stamp=sci.data[bounds].astype(float)
        noise=ff["ERR",sci.ver].data[bounds].astype(float)
        flags=ff["DQ",sci.ver].data[bounds]
        if stamp.shape!=(39,39):
            raise ValueError(f"{band}: target support clipped")
        valid=np.isfinite(stamp)&np.isfinite(noise)&(noise>0)&(flags==0)
        x,y=np.meshgrid(np.arange(xx-19,xx+20),np.arange(yy-19,yy+20))
        near=valid&(np.hypot(x-pos[0],y-pos[1])<=2)
        assert np.any(near)
        index=np.unravel_index(np.argmax(np.where(near,stamp,-np.inf)),stamp.shape)
        peak=(int(x[index]),int(y[index]))
        chip=hdr["CCDCHIP"]
        flam=float(hdr.get("PHOTFLAM",primary.get("PHOTFLAM",0)))
        pivot=calibration.get(chip,{}).get(band)
        methods={}
        for name,center in (("gaia",pos),("peak",peak)):
            rows=[aperture(stamp,noise,valid,x,y,center,rad,plan["skyInnerOuterPixel"])
                  for rad in plan["circlesPixel"]]
            for row in rows:
                if flam>0 and pivot and "netElectrons" in row:
                    factor=flam/primary["EXPTIME"]
                    row.update(densityProxy=row["netElectrons"]*factor,
                               sigmaDiagonalDensityProxy=row["sigmaDiagonalElectrons"]*factor)
            methods[name]=rows
        return dict(band=band, file=path.name, chip=chip, exposureSeconds=primary["EXPTIME"],
                    epoch=year, gain=primary.get("CCDGAIN"), pctecorr=primary.get("PCTECORR"),
                    fluxcorr=primary.get("FLUXCORR"), pivotAngstrom=pivot, photflamHeader=flam,
                    phtflam2=primary.get("PHTFLAM2"), predictedXY=pos.tolist(), peakXY=peak,
                    peakShiftPixel=float(np.linalg.norm(pos-peak)), apertures=methods)


def compare(records,plan):
    rows=[]
    for band in ("F487N","F656N","F657N","F658N"):
        target=records[band]
        key="betacontinuumPairs" if band=="F487N" else "redcontinuumPairs"
        for names in plan[key]:
            blue,red=(records[n] for n in names)
            assert blue["chip"]==red["chip"]==target["chip"]
            p0,p1,p2=(r["pivotAngstrom"] for r in (blue,target,red))
            weight=(p1-p0)/(p2-p0)
            assert 0<weight<1
            for method in ("gaia","peak"):
                apertures=zip(target["apertures"][method],blue["apertures"][method],red["apertures"][method])
                for a,b,c in apertures:
                    row=dict(band=band,anchors=names,centerMethod=method,radiusPixel=a["radiusPixel"])
                    if all("densityProxy" in e for e in (a,b,c)):
                        expected=(1-weight)*b["densityProxy"]+weight*c["densityProxy"]
                        delta=a["densityProxy"]-expected
                        variance=a["sigmaDiagonalDensityProxy"]**2+(
                            (1-weight)*b["sigmaDiagonalDensityProxy"])**2+(weight*c["sigmaDiagonalDensityProxy"])**2
                        row.update(bandDensityProxy=a["densityProxy"],continuumProxy=expected,
                                   excessFraction=delta/expected,diagonalResidualToNoise=delta/np.sqrt(variance))
                    rows.append(row)
    return rows


def main():
    directory, output=map(Path,sys.argv[1:3])
    warnings.filterwarnings("ignore",category=FITSFixedWarning)
    p=checked(directory,"piano.json","5e4e93328ab376eb7aa79d848cfd48cc977c3c8c6015d28cc1abfc950ad2c289")
    a=checked(directory,"acquisizione.json","4e9a3a5aed9c0c773c782247dec3a27a5223813b31860789371b80ed691c9400")
    c=directory/"calibrazione-pivot.json"
    plan=json.loads(p.read_bytes())
    page_pin="c22c5b117c14e5369bc8572a11803ae56d96d550ece26c100e0f0f4d4378ef01"
    if len(sys.argv)==4 and sys.argv[3]=="extract-pivots":
        page=checked(directory,"calibrazione-stsci.html",page_pin)
        tables=pivots(page)
        data=dict(sourceSha256=page_pin, unit="angstrom", chips={
            i:{b:v[b] for b in plan["bands"]} for i,v in tables.items()})
        with c.open("x",encoding="utf-8",newline="\n") as f:
            json.dump(data,f,indent=2,sort_keys=True)
            f.write("\n")
        return
    calibration=json.loads(checked(directory,"calibrazione-pivot.json","ccd78e45efb17e2b75b396df7ce9c782b6a956f6217d05a9433ae16a32b10dff").read_bytes())
    assert calibration["sourceSha256"]==page_pin and calibration["unit"]=="angstrom"
    tables={int(i):row for i,row in calibration["chips"].items()}
    records={row["band"]:inspect(directory,row,plan,tables) for row in json.loads(a.read_bytes())}
    assert len(records)==len(plan["bands"])==12
    data=dict(schema="BKL046_NGC1850_HST_BALMER_CONTINUUM_PROXIES_V1",calibrationPageSha256=page_pin,pivotTableSha256=digest(c),
              planSha256=digest(p),files=records,contrasts=compare(records,plan),
              stellarAbsorptionEstimated=False,apertureCorrectionApplied=False,
              deblendedLineFluxQualified=False,independentSpectrumQualified=False)
    with output.open("x",encoding="utf-8",newline="\n") as f:
        json.dump(data,f,indent=2,allow_nan=False)
        f.write("\n")


if __name__=="__main__":
    main()
