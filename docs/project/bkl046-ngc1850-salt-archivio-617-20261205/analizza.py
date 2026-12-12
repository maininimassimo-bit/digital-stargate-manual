import collections
import hashlib
import json
import math
from pathlib import Path
import sys


def read(path,sha):
    raw=path.read_bytes()
    assert hashlib.sha256(raw).hexdigest()==sha, path.name
    return json.loads(raw)


def rows(reply):
    r=reply["data"]["dataFiles"]
    result={x["id"]:{e["name"]:e["value"] for e in x["metadata"]} for x in r["dataFiles"]}
    assert len(result)==r["pageInfo"]["itemsTotal"]
    return result


def bearing(ra,dec,target):
    x,y,a,b=map(math.radians,(ra,dec,*target))
    dy=math.sin(a-x)*math.cos(b)
    dx=math.cos(y)*math.sin(b)-math.sin(y)*math.cos(b)*math.cos(a-x)
    return math.degrees(math.atan2(dy,dx))%360


def main():
    directory, output=map(Path,sys.argv[1:])
    report=read(directory/"ricerca"/"riscontro.json",
                "25af95df7c9956c3fe8a0757a9595c2f5bee8e3e08dfb787f2f183b12bbdc3a9")
    filters=rows(read(directory/"filtri-risposta.json",
                      "9ac037bb32cd060dfaed20519dd077a44cc1597c438347af1cd09b3f88ae91f6"))
    near=rows(read(directory/"ricerca"/"cone-05arcmin-0000.json",
                   "f3db4eb479c71d39046353db355298e5d262c90b9fddea1233f5264849e0297b"))
    all_rows=report["queries"]
    named=all_rows["name"]["public"]
    assert {row["id"] for row in named}==set(filters)
    assert set(filters)<=set(near)
    assert set(near)=={row["id"] for row in all_rows["cone-05arcmin"]["public"]}
    assert set(near)<{row["id"] for row in all_rows["cone-15arcmin"]["public"]}
    fabry=[]
    for row in named:
        detail=filters[row["id"]]
        assert [detail["energy.min_wavelength"],detail["energy.max_wavelength"]]==row["wavelengthMeters"]
        assert detail["instrument_mode.instrument_mode"]==row["mode"]
        if row["mode"]=="Fabry Perot":
            fabry.append(dict(id=row["id"],file=row["file"],distanceArcmin=row["distanceArcmin"],
                              filter=detail["filter.name"],bandNm=[float(x)*1e9 for x in row["wavelengthMeters"]]))
    assert len(fabry)==len({tuple(x["bandNm"]) for x in fabry})==48
    lo=min(x["bandNm"][0] for x in fabry)
    hi=max(x["bandNm"][1] for x in fabry)
    def candidates(rest_nm):
        target=rest_nm*(1+247.1/299792.458)
        return dict(observedDiagnosticNm=target, archiveIds=[x["id"] for x in fabry
                    if x["bandNm"][0]<=target<=x["bandNm"][1]])
    spectroscopy=[]
    for row in all_rows["cone-05arcmin"]["public"]:
        if row["mode"]=="Spectroscopy":
            item=near[row["id"]]
            assert row["target"]=="N103B" and row["wavelengthMeters"]==[None,None]
            pa=bearing(float(item["position.ra"]),float(item["position.dec"]),report["positionICRSDeg"])
            spectroscopy.append(dict(id=row["id"],proposal=row["proposal"], grating=row["grating"],file=row["file"],
                projectedDistanceArcmin=row["distanceArcmin"],necessarySlitBearingModulo180Deg=pa%180,
                archiveWavelengthKnown=False,actualSlitAngleKnown=False))
    assert len(spectroscopy)==9
    document=dict(schema="BKL046_NGC1850_SALT_SPECTRAL_METADATA_V1",
                  positionICRSDeg=report["positionICRSDeg"],namedRows=len(named),
                  cone5Rows=len(near),cone15Rows=all_rows["cone-15arcmin"]["rows"],
                  fabryPerotRows=fabry,nominalFabryPerotEnvelopeNm=[lo,hi],
                  filterCounts=dict(sorted(collections.Counter(x["filter"] for x in fabry).items())),
                  assumedVelocityKmPerSecond=247.1,
                  hBetaUsingApproximateAirWavelength=candidates(486.1329),
                  hBetaUsingApproximateVacuumWavelength=candidates(486.2683),
                  hAlphaUsingApproximateAirWavelength=candidates(656.28),
                  archiveWavelengthConventionAndFieldSolutionVerified=False, n103bSpectra=spectroscopy,
                  fitsHeadersRead=0, fitsScienceDataRead=0, independentSpectrumQualified=False)
    with output.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(document,f,indent=2)
        f.write("\n")


if __name__=="__main__":
    main()
