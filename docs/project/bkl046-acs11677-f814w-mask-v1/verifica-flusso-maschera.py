"""Evaluate the same F814W native-aperture protocol with candidate short masks."""
from collections import Counter
from contextlib import ExitStack
import json
from pathlib import Path
from runpy import run_path
import sys
from types import SimpleNamespace

base=Path(__file__).resolve().parent
short_source=Path(r"O:\BKL046-ACS11677-F814W-10s-v1")
native=run_path(str(short_source/"verifica-carica-10s.py"))
prior=native["prior"]
np,fits=prior["np"],prior["fits"]
old_result=short_source/"riscontro-carica-f814w-11677-10s.json"
original_bit=np.uint16(4096)
keep_other=np.uint16(0xEFFF)


def read_json(path):
    return json.loads(path.read_bytes())


def replace_4096(table, root, h, masks):
    counts={}
    result={}
    for ext,row in table.items():
        old=np.asarray(h["DQ",ext].data,dtype=np.uint16)
        new=old&keep_other
        if masks:
            leaf=f"{root}_sci{ext}_crmask.fits"
            path=native["load"](base/"export"/leaf,masks[leaf])
            mask=fits.getdata(path)
            assert mask.shape==old.shape and set(np.unique(mask))<={0,1},leaf
            new=np.where(mask==0,new|original_bit,new).astype(np.uint16)
        assert np.array_equal(new&keep_other,old&keep_other)
        result[ext]=dict(row,dq=SimpleNamespace(section=new))
        counts[str(row["chip"])]=dict(original=int(np.count_nonzero(old&original_bit)),
                                        trial=int(np.count_nonzero(new&original_bit)))
    return result,counts


def summarize(results, diagnostic):
    valid=[r for r in results if r["status"]=="MEASURED"]
    agreeing=[r for r in valid if r["longAgreesWithinFivePct"]]
    distinct=lambda rs:len({(r["long"],r["gaiaDR3"]) for r in rs})
    return dict(statuses=Counter(r["status"] for r in results), total=len(results),
                measuredLongSource=distinct(valid), agreeingLongSource=distinct(agreeing),
                uniqueMeasuredSources=len({r["gaiaDR3"] for r in valid}),
                uniqueAgreeingSources=len({r["gaiaDR3"] for r in agreeing}),
                agreeingWithThirdVisitDiagnostic=distinct([r for r in agreeing if r["gaiaDR3"] in diagnostic]))


def main():
    a=sys.argv[1:]
    assert len(a)==len(set(a)) and set(a)<={"--diagnostic","--verify"}
    diag="--diagnostic" in a
    verify="--verify" in a
    reference=read_json(old_result)
    cfg=reference["effectiveProtocol"]
    deep_cfg=dict(cfg,anchorGmag=reference["longAnchorGmag"])
    cat=native["historical"]/"gaia-47tuc.csv"
    ids,values=prior["ast"]["catalogue"](cat,cfg)
    prior["extract"].__globals__["CONFIG"]=cfg
    hashes=read_json(prior["pam_base"]/"protocollo.json")["files"]
    pams={}
    for chip in (1,2):
        p=prior["pam_base"]/f"wfc{chip}_newpam.fits"
        pams[chip]=fits.getdata(native["load"](p,hashes[p.name]))
    mask_file=base/"esito-guest.json"
    masks=None if diag else read_json(mask_file)["manifest"]
    diagnostic_path=base/"riscontro-picchi-controllo.json"
    independent=read_json(diagnostic_path)
    assert independent["frozenTrialSha256"]==native["digest"](old_result)
    supported={r["source"] for r in independent["counts"][0]["details"]
               if r["allFlagged"] and r["exposures"]>=3 and r["spreadPct"]<=15}
    stats={}
    with ExitStack() as stack:
        tables={}
        altered={}
        for root,exposure in native["roots"].items():
            meta=native["files"][root]
            folder=native["historical"] if root in native["longs"] else short_source
            path=native["load"](folder/"flc"/meta["file"],meta["sha256"])
            h=stack.enter_context(fits.open(path,memmap=False))
            hdr=h[0].header
            assert hdr["ROOTNAME"].lower()==root and hdr["EXPTIME"]==exposure
            table=prior["positions"](h,values,deep_cfg if root in native["longs"] else cfg)
            stats[root]={str(row["chip"]):row["stats"] for row in table.values()}
            assert stats[root]==reference["astrometry"][root],root
            if root in native["shorts"]:
                table,altered[root]=replace_4096(table,root,h,masks)
            tables[root]=table
        trials,coverage=native["measure"](tables,ids,values[:,5],pams)
    assert sum(coverage.values())==sum(reference["commonCoverage"].values())
    totals=summarize(trials,supported)
    output=dict(originalTrialSha256=native["digest"](old_result),sameAstrometry=True,sameProjectablePairs=True,
                candidateMaskReceiptSha256=None if diag else native["digest"](mask_file),
                diagnosticRepeatabilitySha256=native["digest"](diagnostic_path),
                optimisticClear4096=diag, updatedDQ4096=altered, tried=totals,
                qualifiedScience=False,scientificClosures=0,
                records=trials)
    body=(json.dumps(output,indent=2,sort_keys=True,allow_nan=False)+"\n").encode()
    name="riscontro-flusso-4096-diagnostico.json" if diag else "riscontro-flusso-maschera.json"
    out=base/name
    if verify:
        assert out.read_bytes()==body
    else:
        with out.open("xb") as f:f.write(body)
    print(json.dumps(totals,sort_keys=True))


if __name__=="__main__":
    main()
