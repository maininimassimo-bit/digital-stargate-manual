"""Attribute the NGC104 outlying aperture difference to radial regions."""
from contextlib import ExitStack
import csv
from hashlib import file_digest
import json
from pathlib import Path
import runpy
import sys

base=Path(__file__).resolve().parent
method=runpy.run_path(str(base/"verifica-flusso-dither.py"))
audit=method["audit"]
photo=method["phot"]
parent=method["parent"]
np,fits=method["np"],method["fits"]
gaia_path=base/"gaia-variabilita-dither.csv"


def need(ok,detail):
    if not ok:
        raise ValueError(detail)


def sha(path):
    with path.open("rb") as stream:
        return file_digest(stream,"sha256").hexdigest()


def radial(first,second,dist):
    valid=(first["hit"]>0)&(second["hit"]>0)
    summary=[]
    for lo,hi in ((16,22),(20,28)):
        sky=valid&(dist>=lo)&(dist<=hi)
        background=[float(np.median(x["mean"][sky])) for x in (first,second)]
        parts=[]
        for inner,outer in ((-1,3),(3,6),(6,9),(9,12)):
            region=valid&(dist>inner)&(dist<=outer)
            rate=[float((stamp["mean"][region]-b).sum()) for stamp,b in
                  zip((first,second),background,strict=True)]
            parts.append(dict(annulus=[inner,outer],rate=rate,vertices=int(region.sum()),
                              secondMinusFirst=rate[1]-rate[0]))
        total=[sum(p["rate"][i] for p in parts) for i in (0,1)]
        loss=total[1]-total[0]
        shell=parts[-1]["secondMinusFirst"]
        summary.append(dict(sky=[lo,hi],background=background,regions=parts,
                            total=total,shell9To12FractionOfTotalDifference=shell/loss))
    return summary


def main():
    difference_path=base/"riscontro-flusso-dither-ngc104.json"
    comparison_path=base/"riscontro-flusso-tre-epoche.json"
    difference=json.loads(difference_path.read_bytes())
    old=json.loads(comparison_path.read_bytes())
    need(sha(gaia_path)=="ca552498004d8b7727d39dd27211cf6c1e67615c5f35f526ae9b6c1a74681656",
         "Gaia result changed")
    with gaia_path.open(newline="",encoding="utf-8-sig") as stream:
        catalog={x["source_id"]:x for x in csv.DictReader(stream)}
    outlier,=[x for x in difference["pairs"]["2025_2026"]["results"] if not x["passesFivePctForAllChoices"]]
    ident=outlier["gaiaDR3"]
    roots,paths,points,pins=parent["load_sources"]()
    group=method["cases"]["2025_2026"]
    pam=photo["pam_base"]
    pam_pins=json.loads((pam/"protocollo.json").read_bytes())["files"]
    area={}
    for chip in (1,2):
        path=pam/f"wfc{chip}_newpam.fits"
        need(sha(path)==pam_pins[path.name],path)
        area[chip]=fits.getdata(path)
    with ExitStack() as stack:
        merged=[]
        for names in group:
            stamps=[]
            for root in names:
                path=paths[root]
                need(sha(path)==roots[root]["sha256"],path)
                h=stack.enter_context(fits.open(path,memmap=False))
                stamp=photo["read"](h,points[root][ident],area)
                need(stamp is not None,root)
                stamps.append(stamp)
            merged.append(method["merge"](stamps))
        radial_rows=radial(*merged,audit["distance"])
    for a,b in zip(radial_rows,outlier["measures"],strict=True):
        need(np.allclose(a["total"],[v["mean"] for v in b["rates"]],rtol=0,atol=1e-9),
             "Flux audit differs")
    cores={}
    for names,data in old["results"].items():
        if data["epochs"]!=["2025","2026"]:
            continue
        match,=[r for r in data["sources"] if r["gaiaDR3"]==ident]
        selected=[m for m in match.get("measures",[]) if m["radius"]==3 and m["status"]=="MEASURED"]
        need(len(selected)==2,names)
        cores[names]=[m["differencePct"] for m in selected]
    values=[d for pair in cores.values() for d in pair]
    payload=dict(source=ident,gaiaCatalogue=catalog[ident],referencePins={
       "gaiaVariability":sha(gaia_path),"apertureComparison":sha(difference_path),
       "singleExposureComparison":sha(comparison_path)},physicalRootCauseEstablished=False,
       directCoreAcrossEpochs=dict(pairs=cores,minDifferencePct=min(values),
                                   maxDifferencePct=max(values)),radialFlux=radial_rows,
       scientificClosures=0)
    data=(json.dumps(payload,indent=2,sort_keys=True,allow_nan=False)+"\n").encode()
    output=base/"riscontro-anomalia-dither-ngc104.json"
    if sys.argv[1:]==["--verify"]:
        need(output.read_bytes()==data,"Replay differs")
    else:
        need(not sys.argv[1:],"Unknown argument")
        with output.open("xb") as stream:
            stream.write(data)
    print(json.dumps(dict(gaia=catalog[ident]["phot_variable_flag"],core=[min(values),max(values)],
                          rings=radial_rows)))


if __name__=="__main__":
    main()
