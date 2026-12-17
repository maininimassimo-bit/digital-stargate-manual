from hashlib import file_digest, sha256
import json
from pathlib import Path
import sys


def pinned_json(path, expected):
    value = path.read_bytes()
    if sha256(value).hexdigest() != expected:
        raise ValueError(f"Different catalog or protocol: {path.name}")
    return json.loads(value)


def main():
    directory, runtime, support, archive = map(Path, sys.argv[1:])
    sys.path.insert(0, str(runtime))
    sys.path.append(str(support))
    import numpy as np
    from astropy.coordinates import SkyCoord
    from astropy.io import fits
    from astropy import units as u
    from astropy.wcs import WCS

    protocol_sha = "72260c3182adc5c477414001bbb95539fd086a1d662c098c445fd95dcc9638d3"
    protocol = pinned_json(archive / "BKL046-30Dor-aperture-diffuse-HST-DeMCELS-20261203" /
                           "protocollo.json", protocol_sha)
    patches = pinned_json(archive / "BKL046-30Dor-MUSE-cubo-ESO-20261203" / "riscontro.json",
                          protocol["museReportSha256"])["rows"]
    stars = pinned_json(archive / "BKL046-F656N-verifica-visite-30Dor-v702" / "gaia-mast-response.json",
                         protocol["gaiaSha256"])["data"]
    catalog = SkyCoord(ra=[row["ra"] for row in stars]*u.deg, dec=[row["dec"] for row in stars]*u.deg)
    low, high = protocol["skyAnnulusArcsec"]
    step = protocol["gridArcsec"]
    plane = np.arange(-high, high+step/2, step)
    x, y = [v.ravel() for v in np.meshgrid(plane, plane)]
    radius = np.hypot(x, y)
    use = radius <= high
    grids = []
    for patch in patches:
        center = SkyCoord(ra=patch["ra"]*u.deg, dec=patch["dec"]*u.deg)
        sky = SkyCoord(lon=x[use]*u.arcsec, lat=y[use]*u.arcsec, frame=center.skyoffset_frame()).icrs
        near = catalog[catalog.separation(center) < (high+2)*u.arcsec]
        clear = sky.match_to_catalog_sky(near)[1].arcsec >= protocol["gaiaExclusionArcsec"] if len(near) else np.ones(len(sky),dtype=bool)
        grids.append((sky, clear))
    verified = {
        "u5bd0305r":"80bdf749e253ff1904673eb61703846732eab4f63adb36de111820beeb3beebe",
        "u5bd0306m":"e66a40e626dd65d735f3d666917e81bfdb889b61cd995fda16c97819680120c2",
    }
    visit = {}
    values = {}
    for obs, digest in verified.items():
        path = directory/(obs+"_flt.fits")
        with path.open("rb") as stream:
            if file_digest(stream,"sha256").hexdigest() != digest:
                raise ValueError(f"Archive differs: {obs}")
        with fits.open(path, checksum=True) as hdus:
            hdr = hdus[0].header
            if (hdr["PROPOSID"], hdr["INSTRUME"], hdr["FILTNAM1"], hdr["ROOTNAME"], hdr["EXPTIME"]) != (8163,"WFPC2","F656N",obs,400):
                raise ValueError(f"Unexpected exposure identity: {obs}")
            visit[obs] = dict(mjd=hdr["EXPSTART"], exptime=hdr["EXPTIME"])
            wcs = [WCS(hdus["SCI", chip].header, hdus).celestial for chip in range(1,5)]
            values[obs] = []
            for sky, _ in grids:
                matches = np.full((4,len(sky)),np.nan)
                for chip, transform in enumerate(wcs,1):
                    sci,dq,err = (hdus[k,chip].data for k in ("SCI","DQ","ERR"))
                    if sci.shape != dq.shape or sci.shape != err.shape:
                        raise ValueError(f"SCI/DQ/ERR mismatch: {obs}")
                    px, py = transform.world_to_pixel(sky)
                    finite = np.isfinite(px)&np.isfinite(py)
                    ix = np.rint(np.where(finite,px,-1)).astype(int)
                    iy = np.rint(np.where(finite,py,-1)).astype(int)
                    good = np.flatnonzero(finite&(ix>=0)&(iy>=0)&(ix<sci.shape[1])&(iy<sci.shape[0]))
                    at = iy[good],ix[good]
                    ok = (dq[at]==protocol["hstDqRequired"])&np.isfinite(sci[at])&np.isfinite(err[at])&(err[at]>0)
                    matches[chip-1,good[ok]] = sci[at][ok]/hdr["EXPTIME"]
                valid = np.count_nonzero(np.isfinite(matches),axis=0)==1
                counts = np.where(valid,np.nansum(matches,axis=0),np.nan)
                values[obs].append(counts)
    reports=[]
    for i, patch in enumerate(patches):
        clear = grids[i][1]
        images = {name: samples[i] for name,samples in values.items()}
        common = clear & np.logical_and.reduce([np.isfinite(row) for row in images.values()])
        for r in protocol["radiiArcsec"]:
            signal,annulus = radius[use]<=r, (radius[use]>=low)&(radius[use]<=high)
            s,a = common & signal, common & annulus
            fraction = [float(s.sum()/signal.sum()),float(a.sum()/annulus.sum())]
            passed = min(fraction)>=protocol["minimumCommonFraction"]
            row = dict(pixel=patch["musePixel"],radius=r,signalFraction=fraction[0],
                       annulusFraction=fraction[1],passes=passed)
            if passed:
                row["netCountsPerSecond"]={name:float(np.mean(data[s])-np.median(data[a]))
                                            for name,data in images.items()}
            reports.append(row)
            print(row)
    result = dict(schema="BKL046_30DOR_WFPC2_MATCHED_APERTURES_V1",protocolSha256=protocol_sha,
                  fitsSha256=verified, exposures=visit, rows=reports, psfMatchingPerformed=False,
                  crossInstrumentPhotometryQualified=False, nativeExecutions=0)
    with (directory/"copertura-fits.json").open("x", encoding="utf-8", newline="\n") as out:
        json.dump(result,out,indent=2,allow_nan=False)
        out.write("\n")


if __name__ == "__main__":
    main()
