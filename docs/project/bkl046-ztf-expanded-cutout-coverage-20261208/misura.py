"""Apply the unchanged fixed-width estimator to broader public ZTF cutouts."""
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys
import tempfile

ROOT=Path(__file__).parent
PRIOR=ROOT.parent/"BKL046-ZTF-PSF-Trasferimento-Multiennale-20261208"
PLAN_PIN="2ac879e446d9a47d4ab64adc3763173f0d0ce0b9441a13dee49e30f0282e2f6f"
EXP_PIN="cff6a21883e04d51f9097e151894a71cc808be34ace60a183ce235672f3a2c44"


def exact(path,pin):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=pin:
        raise ValueError(f"Pin differs: {path.name}")
    return raw


def summary(rows,factor):
    field=str(factor)
    counts={}
    for metric in ("absoluteMedianMag","centeredP90Mag"):
        diffs=[row["widths"][field][metric]-row["widths"]["1.0"][metric] for row in rows]
        counts[metric]={"lower":sum(d<0 for d in diffs),"equal":sum(d==0 for d in diffs),
                        "higher":sum(d>0 for d in diffs),
                        "medianDifference":median(diffs) if diffs else None}
    return counts


def footprint_diagnostics(measure, original_root, original_index, candidate_root, candidate_index, ref):
    fits_reader=measure["read_image"]
    make_wcs=measure["WCS"]
    np=measure["np"]
    result={}
    for kind in ("sciimg","mskimg"):
        original,candidate=original_index[ref,kind],candidate_index[ref,kind]
        a,head_a=fits_reader(exact(original_root/original["file"],original["sha256"]))
        b,head_b=fits_reader(exact(candidate_root/candidate["file"],candidate["sha256"]))
        p,q=make_wcs(head_a).celestial,make_wcs(head_b).celestial
        y,x=a.shape
        yb,xb=b.shape
        px=np.array([0,0,x-1,x-1])
        py=np.array([0,y-1,0,y-1])
        ra,dec=p.pixel_to_world_values(px,py)
        X,Y=q.world_to_pixel_values(ra,dec)
        contains=bool(np.isfinite(X).all() and np.isfinite(Y).all() and
                      X.min()>=-.05 and Y.min()>=-.05 and X.max()<=xb-1+.05 and Y.max()<=yb-1+.05)
        result[kind]={"original":[int(x),int(y)],"candidate":[int(xb),int(yb)],
                      "containsOriginalCorners":contains,"morePixels":xb*yb>x*y}
    return result


def main(output, manifest_pin, full_pin):
    plan=json.loads(exact(ROOT/"protocollo.json",PLAN_PIN))
    basis=json.loads(exact(PRIOR/"protocollo.json",plan["originalPlanSha256"]))
    old_report=exact(PRIOR/"riscontro-esplorativo.json",plan["originalExploratoryReportSha256"])
    old_pairs={tuple(row["visits"]):row for row in json.loads(old_report)["pairs"]}
    old_acq=json.loads(exact(PRIOR/"acquisizione.json",plan["originalAcquisitionSha256"]))
    old_recovery=json.loads(exact(PRIOR/"recupero.json",plan["originalRecoverySha256"]))
    acquired=json.loads(exact(ROOT/"acquisizione.json",manifest_pin))
    full=json.loads(exact(ROOT/"quadranti-range.json",full_pin))
    retry_pin="4a54d46da066a07f73919e44ca8d6f0ffa9539f6479fa6ce281c3d5eedeb66d3"
    retry=json.loads(exact(ROOT/"recupero.json",retry_pin))
    if retry["originalAcquisitionSha256"]!=manifest_pin or any(r["products"] for r in retry["cutouts"]):
        raise ValueError("Unexpected fallback acquisition material")
    probe_pin="56cc0b9e1dfc2d8dcb3f0f508574b7b30a3124f9f9d6de9c5969b32641949974"
    if full["probeSha256"]!=probe_pin:
        raise ValueError("Unexpected full product provenance")
    exact(ROOT/"sonda-quadranti.json",probe_pin)
    complete_full={entry["ref"]:entry for entry in full["visits"] if entry["complete"]}
    driver=PRIOR/"misura.py"
    source=exact(driver,plan["measurementSha256"]).decode()
    module=dict(__name__="fixed_measurement_replay",__file__=str(driver))
    exec(compile(source,str(driver),"exec"),module)
    with tempfile.TemporaryDirectory(prefix="replay-",dir=ROOT) as temp:
        replay=Path(temp)/"report.json"
        module["main"](replay,plan["originalRecoverySha256"],True)
        if replay.read_bytes()!=old_report:
            raise ValueError("Frozen earlier report was not reproduced")

    # Redirect only the input directory for the newly available PSFs.
    needle='ROOT/"psf"/entry["file"]'
    if source.count(needle)!=1:
        raise ValueError("PSF relocation boundary changed")
    module=dict(__name__="new_measurement",__file__=str(driver))
    exec(compile(source.replace(needle,'PSF_ROOT/entry["file"]'),str(driver),"exec"),module)
    older_cutouts=module["CUTOUTS"]
    explore=json.loads(exact(PRIOR/"protocollo-esplorativo.json",EXP_PIN))
    ids,sky=module["prepare_catalogue"](exact(PRIOR/"ps1.csv",old_acq["catalogSha256"]),explore)
    if len(ids)!=json.loads(old_report)["ps1Selection"]:
        raise ValueError("Original exploratory stellar roster changed")
    factors=tuple(plan[name] for name in ("nominalFactor","primaryFactor","descriptiveFactor"))

    old_products={}
    for leaf in ("acquisizione.json","recupero.json","recupero-2.json"):
        for row in json.loads(exact(older_cutouts/leaf,basis["cutoutManifestSha256"][leaf])):
            key=row["ref"],row["kind"]
            if key in old_products and not old_products[key].get("unavailable"):
                raise ValueError("Unexpected replacement of a present cutout")
            old_products[key]=row

    refs=sorted(ref for pair in plan["pairs"] for ref in pair["visits"])
    new_cutouts={row["ref"]:row for row in acquired["cutouts"]}
    if len(refs)!=len(set(refs)) or sorted(new_cutouts)!=refs or len(refs)!=len(acquired["cutouts"]):
        raise ValueError("Acquisition visit roster")
    old_psf={row["ref"]:row for row in old_acq["psfProducts"]+old_recovery}
    psfs={row["ref"]:row for row in acquired["centrePSFRetries"]}
    if set(psfs)!={ref for ref,row in old_psf.items() if row.get("unavailable")}:
        raise ValueError("Unexpected PSF recovery roster")

    visit_data,conditions={},{}
    for ref in refs:
        selected_psf=psfs.get(ref,old_psf[ref])
        current=new_cutouts[ref]
        state={"cutoutSource":"original","archiveCenterPSFMissing":bool(selected_psf.get("unavailable"))}
        chosen=old_products
        module["CUTOUTS"]=older_cutouts
        if current["products"] or ref in complete_full:
            products=complete_full[ref]["products"] if ref in complete_full else current["products"]
            candidate={(row["ref"],row["kind"]):row for row in products}
            if set(candidate)!={(ref,"sciimg"),(ref,"mskimg")}:
                raise ValueError("Unpaired candidate products")
            source_folder=ROOT/("quadranti-range" if ref in complete_full else "cutouts")
            geometry=footprint_diagnostics(module,older_cutouts,old_products,source_folder,candidate,ref)
            state["comparisonFootprint"]=geometry
            if ref not in complete_full:
                if current["sizeArcmin"] not in plan["cutoutPriorityArcmin"]:
                    raise ValueError("Unexpected requested cutout size")
                state["archiveRequestedSizeArcmin"]=current["sizeArcmin"]
            if all(row["morePixels"] and row["containsOriginalCorners"] for row in geometry.values()):
                state["cutoutSource"]="fullQuadrant" if ref in complete_full else "expanded"
                chosen=candidate
                module["CUTOUTS"]=source_folder
        if not state["archiveCenterPSFMissing"]:
            module["PSF_ROOT"]=ROOT/"new-psf" if ref in psfs else PRIOR/"psf"
            visit_data[ref],diagnostic=module["measure"](ref,chosen,selected_psf,factors,ids,sky)
            state.update(diagnostic)
        conditions[ref]=state

    pairs=module["outcomes"](plan["pairs"],visit_data,factors,plan["minimumPairsStars"])
    for row in pairs:
        earlier=old_pairs[tuple(row["visits"])]
        row["originalScored"]="widths" in earlier
        row["originalSharedStars"]=earlier.get("sharedStars")
    scored=[row for row in pairs if "widths" in row]
    groups={"all":scored,"newlyMeasurable":[r for r in scored if not r["originalScored"]],
            "previouslyMeasurable":[r for r in scored if r["originalScored"]]}
    report={"schema":"BKL046_ZTF_EPOCH_TRANSFER_EXPANDED_RESULT_V1","protocolSha256":PLAN_PIN,
            "acquisitionSha256":manifest_pin,"fallbackSha256":retry_pin,"fullProductSha256":full_pin,
            "originalReportReplayed":True,"rangeResponsesWithFitsPrefix":sum(
                item["fitsPrefixRead"] for item in json.loads(exact(ROOT/"sonda-quadranti.json",probe_pin))["probes"]),
            "fullQuadrantsAvailable":len(complete_full),
            "pairsPlanned":len(pairs),"pairsScored":len(scored),"selectedPS1":len(ids),
            "visitsExpanded":sum(row["cutoutSource"]!="original" for row in conditions.values()),
            "visitDiagnostics":conditions,"pairs":pairs,
            "comparison":{group:{"count":len(rows),"primary":summary(rows,factors[1]),
                                 "descriptive":summary(rows,factors[2])} for group,rows in groups.items()},
            "scientificClosures":0,"nativeExecutions":0}
    with output.open("x",encoding="utf-8",newline="\n") as file:
        json.dump(report,file,indent=2,sort_keys=True,allow_nan=False)
        file.write("\n")


if __name__=="__main__":
    main(Path(sys.argv[1]),sys.argv[2],sys.argv[3])