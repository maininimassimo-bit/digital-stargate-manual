"""Distinguish differential centroid repeatability from agreement with Gaia."""
from hashlib import file_digest, sha256
import json
from pathlib import Path
import sys
import warnings


def checked(path, expected):
    raw = path.read_bytes()
    assert sha256(raw).hexdigest() == expected, path
    return json.loads(raw)


def main(root, previous, volume, deps, pin):
    sys.path.insert(0, str(deps))
    import astropy
    from astropy.io import fits
    from astropy.wcs import WCS, FITSFixedWarning
    import numpy as np

    assert (np.__version__, astropy.__version__) == ("2.3.5", "7.2.0")
    warnings.filterwarnings("ignore", category=FITSFixedWarning)
    protocol = checked(root/"protocollo.json", pin)
    base = checked(previous/"riepilogo.json", protocol["previousReport"])
    independent = checked(previous/"verifica.json", protocol["previousSummary"])
    previous_plan = checked(previous/"protocollo.json", base["protocolSha256"])
    assert independent["reportSha256"] == protocol["previousReport"]
    short, long = previous_plan["observations"]
    fields = {(cell["observation"], cell["chip"]): {r["sourceId"]:r for r in cell["rows"] if "heldout" in r}
              for cell in base["fields"]}
    wcs = {}
    for folder, digest in previous_plan["acquisitions"].items():
        for line in checked(volume/folder/"acquisizione.json", digest)["records"]:
            name = line["observation"]
            if name not in (short, long):
                continue
            entry, = line["entries"]
            path = volume/folder/"source"/entry["file"]
            with path.open("rb") as stream:
                assert file_digest(stream, "sha256").hexdigest() == entry["sha256"]
            with fits.open(path,memmap=True) as file:
                h = file[0].header
                seconds = 35 if name == short else 350
                assert (h["ROOTNAME"].lower(),h["TARGNAME"],h["PROPOSID"],h["FILTER"],h["EXPTIME"]) == (
                        name,"47TUC",11452,"F606W",seconds)
                for sci in (extension for extension in file if extension.name=="SCI"):
                    key = (name, int(sci.header["CCDCHIP"]))
                    assert key not in wcs
                    wcs[key] = WCS(sci.header,file).celestial
    assert len(wcs) == 4

    def summary(v):
        d = np.linalg.norm(v,axis=1)
        return dict(median=float(np.median(d)), p90=float(np.quantile(d,.9)),
                    atMostQuarter=int(np.count_nonzero(d<=.25)), maximum=float(d.max()))

    output = []
    for chip in (1,2):
        a, b = (fields[(observation,chip)] for observation in (short,long))
        cohort = sorted(set(a)&set(b))
        assert len(cohort) == independent["pairedOnSameSource"][str(chip)]["common"]
        short_wcs,long_wcs = wcs[short,chip],wcs[long,chip]

        def native(rows, name):
            return np.array([rows[identity][name] for identity in cohort])

        def to_short(points):
            sky = long_wcs.pixel_to_world_values(*points.T)
            return np.array(short_wcs.world_to_pixel_values(*sky)).T

        measured_a, measured_b = native(a,"center"), to_short(native(b,"center"))
        ref_a, ref_b = native(a,"projection"), to_short(native(b,"projection"))
        change = measured_b-measured_a
        gaia_a, gaia_b = measured_a-ref_a, measured_b-ref_b
        transport = ref_b-ref_a
        assert np.isfinite([change,gaia_a,gaia_b,transport]).all()
        assert np.allclose(change,gaia_b-gaia_a+transport,rtol=0,atol=1e-12)
        assert np.max(abs(np.linalg.norm(gaia_a,axis=1)-[a[i]["heldout"]["raw"] for i in cohort])) < 1e-12
        corr = [float(np.corrcoef(gaia_a[:,axis],gaia_b[:,axis])[0,1]) for axis in range(2)]
        metrics = dict(shortToGaia=summary(gaia_a),longToGaia=summary(gaia_b),repeatability=summary(change),
                       referenceTransport=summary(transport),gaiaResidualCorrelationsXY=corr)
        rows = [dict(sourceId=identity, differentialXY=delta.tolist(), shortGaiaXY=ar.tolist(),
                     longGaiaXY=br.tolist(), referenceTransportXY=ref.tolist())
                for identity,delta,ar,br,ref in zip(cohort,change,gaia_a,gaia_b,transport,strict=True)]
        output.append(dict(chip=chip,pairs=len(cohort),metrics=metrics,rows=rows))
    assert sum(cell["pairs"] for cell in output)==424
    report = dict(schema=protocol["schema"],protocolSha256=pin,byChip=output,
                  samePointingOnly=True,independentAstrometricTruth=False,scientificClosures=0,nativeExecutions=0)
    raw = (json.dumps(report,indent=2,sort_keys=True,allow_nan=False)+"\n").encode()
    with (root/"riepilogo.json").open("xb") as file:
        file.write(raw)
    print(sha256(raw).hexdigest())


if __name__ == "__main__":
    main(*map(Path,sys.argv[1:5]),sys.argv[5])
