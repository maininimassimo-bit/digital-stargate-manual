"""Attribute the common M20 support loss to fixed survey masks."""
import gzip
from hashlib import sha256
from io import BytesIO
from itertools import combinations
import json
from pathlib import Path
import sys


MASKED="BKL046-M20-ZTF-Convoluzione-Maschera-20261207/verifica.py"
MASKED_PIN="9c6d98b68c8ee5359b34738cc8ab72733ab67a64ef2c68220d40913c52886823"
BASE="BKL046-M20-ZTF-Convoluzione-Maschera-20261207/riscontro.json"
BASE_PIN="97b45f9b69ec094cfdf7ad5c1a978fe1ba911fbea5be58e5eeafc82707a4fa2d"
SHASSA="BKL046-M8-M20-SHASSA-riferimento-v1/153.sm.fits.gz"
SHASSA_PIN="8441f1c58a9b5fef062a6475a2a0b4b420e44df521ca0c3a46e78d75651c019f"


def need(condition,reason):
    if not condition:
        raise ValueError(reason)


def pinned(root,file,expected):
    raw=(root/file).read_bytes()
    need(sha256(raw).hexdigest()==expected,"SOURCE:"+file)
    return raw


def measurement(root):
    shassa=pinned(root,SHASSA,SHASSA_PIN)

    def audit(np,tools,visits,sky,common,xs,ys,angular,ha,red,i_band):
        labels=tuple(v[0] for v in visits)+("VPHAS-ha","VPHAS-r","VPHAS-i")
        valid=tuple(np.isfinite(v) for v in (*angular,ha,red,i_band))
        need(len(labels)==len(valid)==7,"MASK_ROSTER")
        need(all(v.shape==common.shape for v in valid),"MASK_SHAPES")
        with tools["fits"].open(BytesIO(gzip.decompress(shassa))) as hdus:
            hdr=hdus[0].header
            need(hdr["BUNIT"]=="dR","SHASSA_UNIT")
            ref=hdus[0].data
            x,y=tools["WCS"](hdr,fix=False).celestial.world_to_pixel(sky[:,12])
            slots=[]
            for a,b in zip(x,y,strict=True):
                key=None
                if np.isfinite([a,b]).all():
                    i,j=round(a),round(b)
                    if 0<=i<ref.shape[1] and 0<=j<ref.shape[0] and np.isfinite(ref[j,i]):
                        key=(i,j)
                slots.append(key)

        baseline=common.sum(axis=1)>=20
        gx,gy=np.median(xs[baseline]),np.median(ys[baseline])
        groups=(xs>=gx).astype(int)+2*(ys>=gy).astype(int)
        scenarios=[]
        for count in range(len(labels)+1):
            for subset in combinations(range(len(labels)),count):
                mask=common.copy()
                for index in subset:
                    mask &= valid[index]
                pass_cell=(mask.sum(axis=1)>=20)
                chosen=np.flatnonzero(pass_cell)
                coarse={slots[i] for i in chosen if slots[i] is not None}
                per_group=[int((pass_cell&(groups==group)).sum()) for group in range(4)]
                scenarios.append(dict(applied=[labels[i] for i in subset],
                                      cells=int(len(chosen)),samples=int(mask[pass_cell].sum()),
                                      shassaPixels=len(coarse),fineCellsByOriginalQuadrant=per_group))
        return scenarios

    return audit


def main(root,work,assets):
    original=json.loads(pinned(root,BASE,BASE_PIN))
    wrapped=pinned(root,MASKED,MASKED_PIN).decode("utf-8-sig")
    insertion='    source=raw.decode("utf-8-sig")'
    replace='''
    hook='        angular=ztf_target(np,visits,sky,target_factors,positions)'
    need(source.count(hook)==1,"COVERAGE_HOOK")
    source=source.replace(hook,hook+'\\n        final["coverageFactorial"]=coverage_audit(np,tools,visits,sky,common,xs,ys,angular,ha["broad"],red["broad"],i_band["broad"])')
'''
    need(wrapped.count(insertion)==1,"MASKED_DRIVER_HOOK")
    wrapped=wrapped.replace(insertion,insertion+replace)
    space='    scope["sample"]=make_sampler(scope["sample"],diagnostics)'
    need(wrapped.count(space)==1,"MASKED_SCOPE")
    wrapped=wrapped.replace(space,space+'\n    scope["coverage_audit"]=coverage_audit')
    # The additional callback is passed through the driver into the nested evaluator.
    needle='    source=source.replace(hook,hook+'
    index=wrapped.index(needle)
    wrapped=wrapped[:index]+'''
    needle="vphas_target=vphas_target,ztf_target=ztf_target,final=final)"
    need(source.count(needle)==1,"OUTER_SCOPE")
    source=source.replace(needle,needle[:-1]+",coverage_audit=coverage_audit)")
    needle="vphas_target=vphas,ztf_target=ztf,final=final)"
    need(source.count(needle)==1,"MID_SCOPE")
    source=source.replace(needle,needle[:-1]+",coverage_audit=coverage_audit)")
'''+wrapped[index:]
    scope=dict(__name__="m20_mask_attribution",coverage_audit=measurement(root),need=need)
    exec(compile(wrapped,str(root/MASKED),"exec"),scope)
    report=scope["main"](root,work,assets)
    scenarios=report["result"].pop("coverageFactorial")
    need(json.loads(json.dumps(report,allow_nan=False))==original,"MASKED_REPORT_REPLAY")
    need(len(scenarios)==128 and scenarios[0]["cells"]==990 and
         scenarios[-1]["cells"]==122 and scenarios[-1]["shassaPixels"]==83,"ANCHOR_SUPPORT")
    index={frozenset(case["applied"]):case for case in scenarios}
    for constraints,row in index.items():
        for label in constraints:
            looser=index[constraints-{label}]
            need(all(row[key]<=looser[key] for key in ("cells","samples","shassaPixels")),"SUPPORT_MONOTONICITY")
    return dict(schema="BKL046_M20_KERNEL_FOOTPRINT_ATTRIBUTION_V1",pins={MASKED:MASKED_PIN,BASE:BASE_PIN,SHASSA:SHASSA_PIN},
                nativeCenterMasksRetained=True,nominalFwhmArcsec=5,requiredShassaPixels=250,
                tests=scenarios,counterfactualOnly=True,nativeExecutions=0,scientificClosures=0)


if __name__=="__main__":
    report=main(Path(sys.argv[1]),Path(sys.argv[2]),Path(sys.argv[3]))
    with Path(sys.argv[4]).open("x",encoding="utf-8",newline="\n") as out:
        json.dump(report,out,sort_keys=True,indent=2,allow_nan=False)
        out.write("\n")
