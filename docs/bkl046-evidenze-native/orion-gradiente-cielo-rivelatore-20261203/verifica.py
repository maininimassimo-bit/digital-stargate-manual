from hashlib import sha256
import itertools
import json
from pathlib import Path
import sys
from zipfile import ZipFile


def pin(path, expected):
    value = path.read_bytes()
    if sha256(value).hexdigest() != expected:
        raise ValueError(f"Different content at {path}")
    return value


def main():
    runtime, volume, archive, output = map(Path, sys.argv[1:])
    sys.path.insert(0,str(runtime))
    from io import BytesIO
    import numpy as np
    import astropy.units as u
    from astropy.coordinates import SkyCoord
    from astropy.io import fits
    from astropy.wcs import WCS

    sample_pin = "0f49845acc5fd217469c00db120879324ae63f24c2e809d46593a12794d5d26d"
    report = json.loads(pin(volume/"BKL046-MARS-Orion-riscontro-WCS-epoche-SkyMapper-20261203"/"riscontro.json",sample_pin))
    new_dir = volume/"BKL046-MARS-Orion-copertura-epoche-SkyMapper-20261203"
    manifest = json.loads(pin(new_dir/"acquisizione.json",
                        "06bec58908abdfe9acc3f0aa44b35fc192cfc3c80f38b65603da7a2aa41bd7a8"))
    queries = json.loads(pin(new_dir/"riscontro.json",manifest["queryReportSha256"]))
    old_dir = volume/"BKL046-MARS-DECam-riferimento-r-v1"
    old = json.loads(pin(old_dir/"acquisizione.json",
                        "ad724f0c0be0b026631fdbd410433d47dd59bfc2d857f7fa70c06542f234d81d"))
    centre_pins = {r["ImageId"]:r["fits"] for r in old if r["Field"]=="Orion"}
    archive_pin = "60f802aa14ef992763e2370d565c4b2791cebede7cb60e7e5c5b233c0fc5e775"
    with ZipFile(BytesIO(pin(archive/"BKL046-MARS-DECam-SkyMapper-campo-v1.zip",archive_pin))) as z:
        outer = json.loads(z.read("riscontro-posizioni.json"))["fields"]["Orion"]
        outer_raw = {}
        for r in outer["epochs"]:
            entry = r["assets"]["fits"]
            raw = z.read(entry["file"])
            if sha256(raw).hexdigest()!=entry["sha256"]:
                raise ValueError("Archived SkyMapper image differs")
            outer_raw[r["image"]] = raw
    new_pins = {(a["label"],a["image"]):a for a in manifest["assets"] if a["kind"]=="fits"}
    positions = {q["label"]:q["icrs"] for q in queries["queries"]}

    def exposure(frame, name):
        if frame=="center" and name in centre_pins:
            entry = centre_pins[name]
            return pin(old_dir/entry["file"],entry["sha256"])
        if frame.startswith("outer") and name in outer_raw:
            return outer_raw[name]
        entry = new_pins[frame,name]
        return pin(new_dir/entry["file"],entry["sha256"])

    def heading(vector, sky):
        x,y = vector
        return float(np.degrees(np.arctan2(x,y) if sky else np.arctan2(y,x)) % 360)

    def signed_difference(a,b):
        return float((b-a+180)%360-180)

    def fit(points, data):
        x,y = (points-points.mean(axis=0)).T
        matrix = np.column_stack((np.ones(len(points)),x,y))
        coef,_,rank,_ = np.linalg.lstsq(matrix,data,rcond=None)
        if rank!=3:
            raise ValueError("Rank deficient plane")
        resid=data-matrix@coef
        centered=data-data.mean()
        slope=coef[1:]
        return slope,float(1-np.dot(resid,resid)/np.dot(centered,centered))

    def measure(points, values, names, region, patch):
        label=f"outer-{patch[0]}{patch[1]}" if region=="outer" else "center"
        origin = SkyCoord(*positions[label],unit="deg")
        # A subtile covers 5 cells of the original 0.6/257-degree tangent grid.
        scale = (0.6/257)*3600*5
        nominal = points*scale
        groups = points[:,0]
        rows = {}
        for i,name in enumerate(names):
            slope,r2 = fit(nominal,values[:,i])
            held = []
            for g in np.unique(groups):
                train = groups!=g
                v,_ = fit(nominal[train],values[train,i])
                held.append(heading(v, True))
            record=dict(skyGradientPerArcsec=slope.tolist(), skyPositionAngleDeg=heading(slope,True),
                        planeR2=r2, leaveOneColumnSkyPositionAnglesDeg=held)
            if "-" in name:
                with fits.open(BytesIO(exposure(label,name))) as h:
                    hdr = h[0].header
                    if hdr["FILTER"]!="r":
                        raise ValueError("Unexpected filter")
                    w=WCS(hdr).celestial
                    around=[origin,origin.directional_offset_by(90*u.deg,1*u.arcsec),
                            origin.directional_offset_by(0*u.deg,1*u.arcsec)]
                    px,py=w.world_to_pixel(SkyCoord(around))
                    dx,dy=px[1:]-px[0],py[1:]-py[0]
                    derivative=np.array([dx,dy])
                    if not np.isfinite(derivative).all() or abs(np.linalg.det(derivative))<1e-4:
                        raise ValueError("Invalid local WCS differential")
                    gradient=np.linalg.solve(derivative.T,slope)
                    record.update(detectorGradientPerPixel=gradient.tolist(),
                                  detectorAngleDeg=heading(gradient,False),
                                  skyEastInDetectorDeg=heading(derivative[:,0],False),
                                  wcsPixelPerArcsec=derivative.tolist(),
                                  imageSeconds=float(hdr["EXPTIME"]))
            rows[name]=record
        pairs=[]
        for a,b in itertools.combinations((name for name in names if "-" in name),2):
            r1,r2 = rows[a],rows[b]
            fields = (("skyPositionAngleDeg","skyGradientChangeDeg"),
                      ("detectorAngleDeg","detectorGradientChangeDeg"),
                      ("skyEastInDetectorDeg","relativeDetectorRollDeg"))
            pair={out:signed_difference(r1[key],r2[key]) for key,out in fields}
            pair.update(first=a,second=b)
            pairs.append(pair)
        return dict(exposures=rows,skyMapperPairs=pairs)

    cases=[]
    for row in report["cases"]:
        coords = np.array(row["matchedSubtiles"],dtype=int)
        measurements = {region:measure(coords,np.array(row[region+"Medians"]),row[region]["exposures"],
                                       region,row["patch"]) for region in ("center","outer")}
        cases.append(dict(case=row["case"], patch=row["patch"], support=len(coords),measurements=measurements))
    out=dict(schema="BKL046_ORION_GRADIENT_SKY_DETECTOR_FRAMES_V1", sourceReportSha256=sample_pin,
             skyMapperOuterArchiveSha256=archive_pin, cases=cases, scientificClosures=0,pixInsightStarted=False)
    with output.open("x", encoding="utf-8", newline="\n") as dest:
        json.dump(out,dest,indent=2,allow_nan=False)
        dest.write("\n")
    for case in cases:
        for region,r in case["measurements"].items():
            print(case["case"],case["patch"],region,[
                [p["first"],p["second"]]+[round(p[k],2) for k in
                ("skyGradientChangeDeg","detectorGradientChangeDeg","relativeDetectorRollDeg")]
                for p in r["skyMapperPairs"]])


if __name__=="__main__":
    main()

