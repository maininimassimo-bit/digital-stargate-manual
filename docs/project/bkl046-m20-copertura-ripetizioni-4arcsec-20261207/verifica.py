"""Audit where repeat coverage can be retained using a different visit roster."""
import gzip
from hashlib import sha256
from io import BytesIO
from itertools import combinations
import json
from pathlib import Path
import sys


DRIVER="BKL046-M20-Risoluzione-4arcsec-20261207/prova.py"
BASE="BKL046-M20-Risoluzione-4arcsec-20261207/riscontro.json"
REFERENCE="BKL046-M8-M20-SHASSA-riferimento-v1/153.sm.fits.gz"
PINS={
    DRIVER:"64888c104a1b5e45cab1798a927617413777bf83196e21b930f03a879f7555ec",
    BASE:"138ea047ef541f1f46c7a34582cabb0d304fb0d54187f4d67e99f96300c83e89",
    REFERENCE:"8441f1c58a9b5fef062a6475a2a0b4b420e44df521ca0c3a46e78d75651c019f",
}


def pinned(root,file):
    raw=(root/file).read_bytes()
    if sha256(raw).hexdigest()!=PINS[file]:
        raise ValueError("SOURCE:"+file)
    return raw


def patch(source,old,new):
    if source.count(old)!=1:
        raise ValueError("INTERFACE:"+old)
    return source.replace(old,new)


def audit_callback(reference):
    def audit(np,tools,visits,sky,common,xs,ys,angular,bands):
        if len(visits)!=4 or len(bands)!=3:
            raise ValueError("VISIT_ROSTER")
        science=np.isfinite(np.stack(angular))
        support=common & np.all(np.isfinite(np.stack(bands)),axis=0)
        orig=common.sum(axis=1)>=20
        groups=(xs>=np.median(xs[orig])).astype(int)+2*(ys>=np.median(ys[orig])).astype(int)
        with tools["fits"].open(BytesIO(gzip.decompress(reference))) as hdus:
            hdr=hdus[0].header
            if hdr["BUNIT"]!="dR":
                raise ValueError("SHASSA_UNIT")
            ref=hdus[0].data
            x,y=tools["WCS"](hdr,fix=False).celestial.world_to_pixel(sky[:,12])
            slots={}
            for index,(a,b) in enumerate(zip(x,y,strict=True)):
                if np.isfinite([a,b]).all():
                    i,j=round(a),round(b)
                    if 0<=i<ref.shape[1] and 0<=j<ref.shape[0] and np.isfinite(ref[j,i]):
                        slots[index]=(i,j)
        def describe(cells,samples=None):
            indices=np.flatnonzero(cells)
            return dict(cells=len(indices),shassaPixels=len({slots[i] for i in indices if i in slots}),
                        samples=int(samples[cells].sum()) if samples is not None else None,
                        fineCellsByQuadrant=[int((cells&(groups==group)).sum()) for group in range(4)])
        def selector(valid):
            return describe(valid.sum(axis=1)>=20,valid)
        days=[day for day,_,_,_ in visits]
        by_sample={}
        by_subset={}
        share={}
        for count in (1,2,3,4):
            by_sample[str(count)]=selector(support&(science.sum(axis=0)>=count))
            options=[]
            for sub in combinations(range(len(days)),count):
                shared=support & science[list(sub)].all(axis=0)
                usable=shared.sum(axis=1)>=20
                name="+".join(days[k] for k in sub)
                by_subset[name]=describe(usable,shared)
                options.append(usable)
            good=np.any(options,axis=0)
            share[str(count)]=describe(good)
            share[str(count)]["multipleEligibleRosters"]=int((np.sum(options,axis=0)>1).sum())
        if by_sample["4"]["cells"]!=276 or by_sample["4"]["shassaPixels"]!=147:
            raise ValueError("ANCHOR")
        if any(share[k]["cells"]>by_sample[k]["cells"] for k in share):
            raise ValueError("ROSTER_SUPPORT")
        return dict(sampleWise=by_sample,sameVisitsInCell=share,byFixedVisitSubset=by_subset,
                    vphasCommon=selector(support))
    return audit


def main(root,work,assets):
    reference=pinned(root,REFERENCE)
    prior=json.loads(pinned(root,BASE))
    source=pinned(root,DRIVER).decode("utf-8-sig")

    def instrument_masked(source):
        # The reader builds each survey evaluator in a separate module scope.
        mod='    source=raw.decode("utf-8-sig")'
        source=patch(source,mod,mod+'\n    source=instrument_angular(source)')
        key='    scope["sample"]=make_sampler(scope["sample"],diagnostics)'
        return patch(source,key,key+'\n    scope["coverage_audit"]=coverage_audit')

    def instrument_angular(source):
        hook='        angular=ztf_target(np,visits,sky,target_factors,positions)'
        source=patch(source,hook,hook+'\\n        final["visitCoverage"]=coverage_audit(np,tools,visits,sky,common,xs,ys,angular,(ha["broad"],red["broad"],i_band["broad"]))')
        for needle in ('vphas_target=vphas_target,ztf_target=ztf_target,final=final)',
                       'vphas_target=vphas,ztf_target=ztf,final=final)'):
            source=patch(source,needle,needle[:-1]+',coverage_audit=coverage_audit)')
        return source

    mod='    source=raw.decode("utf-8-sig")'
    source=patch(source,mod,mod+'\n    source=instrument_masked(source)')
    scope_text='    scope=dict(__name__="m20_four_arcsec",target=TARGET)'
    source=patch(source,scope_text,scope_text[:-1]+',coverage_audit=coverage_audit,instrument_angular=instrument_angular)')
    scope=dict(__name__="m20_visited",coverage_audit=audit_callback(reference),
               instrument_masked=instrument_masked,instrument_angular=instrument_angular)
    exec(compile(source,str(root/DRIVER),"exec"),scope)
    report=scope["main"](root,work,assets)
    evidence=report["result"].pop("visitCoverage")
    if json.loads(json.dumps(report,allow_nan=False))!=prior:
        raise ValueError("EXACT_4ARCSEC_REPLAY")
    return dict(schema="BKL046_M20_FOUR_ARCSEC_REPEAT_COVERAGE_V1",pins=PINS,
                minSamplesPerCell=20,requiredShassaPixels=250,result=evidence,
                photometricComparisonsRun=False,scientificClosures=0,nativeExecutions=0)


if __name__=="__main__":
    report=main(Path(sys.argv[1]),Path(sys.argv[2]),Path(sys.argv[3]))
    with Path(sys.argv[4]).open("x",encoding="utf-8",newline="\n") as out:
        json.dump(report,out,sort_keys=True,indent=2,allow_nan=False)
        out.write("\n")
