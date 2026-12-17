"""Map M20 SHASSA deficit under the fixed repeat-observation rule."""
import gzip
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys


DRIVER="BKL046-M20-Copertura-Sei-Visite-20261207/verifica.py"
BASE="BKL046-M20-Copertura-Sei-Visite-20261207/riscontro.json"
REF="BKL046-M8-M20-SHASSA-riferimento-v1/153.sm.fits.gz"
PINS={
    DRIVER:"a3b52c9444632153316357128fdeee10e6cc88bd683939432ea90f5b2e192e9d",
    BASE:"17b330ac594b11d5b06dead166e888caa1954b899970471c8aedc77854dc43b5",
    REF:"8441f1c58a9b5fef062a6475a2a0b4b420e44df521ca0c3a46e78d75651c019f",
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


def locator(reference):
    def locate(np,tools,visits,sky,common,xs,ys,angular,bands):
        if len(visits)!=6:
            raise ValueError("DEFICIT_VISIT_ROSTER")
        eligible=common & np.all(np.isfinite(np.stack(bands)),axis=0)
        visits_per_sample=np.isfinite(np.stack(angular)).sum(axis=0)
        n0=eligible.sum(axis=1)
        n1=(eligible & (visits_per_sample>=1)).sum(axis=1)
        n2=(eligible & (visits_per_sample>=2)).sum(axis=1)
        with tools["fits"].open(BytesIO(gzip.decompress(reference))) as hdus:
            header=hdus[0].header
            if header["BUNIT"]!="dR":
                raise ValueError("SHASSA_UNIT")
            ref=hdus[0].data
            projection=tools["WCS"](header,fix=False).celestial
            x,y=projection.world_to_pixel(sky[:,12])
            slots={}
            for i in np.flatnonzero(n0>=20):
                a,b=x[i],y[i]
                if not np.isfinite([a,b]).all():
                    continue
                u,v=round(a),round(b)
                if 0<=u<ref.shape[1] and 0<=v<ref.shape[0] and np.isfinite(ref[v,u]):
                    slots.setdefault((u,v),[]).append(int(i))
        missing=[]
        already=0
        for (u,v),indices in sorted(slots.items()):
            if any(n2[i]>=20 for i in indices):
                already+=1
                continue
            def deficit(i):
                return max(0,20-int(n2[i]))+max(0,20-int(n1[i]))
            # First favor sky cells feasible in a single exposure, then minimize required new observations.
            i=min(indices,key=lambda k:(int(n1[k]<20),deficit(k),-int(n0[k]),k))
            min_visits=1 if n1[i]>=20 else 2
            representative=sky[i]
            positions=[]
            valid=eligible[i]
            for sample in np.flatnonzero(valid):
                point=representative[sample].icrs
                positions.append([float(point.ra.deg),float(point.dec.deg),int(visits_per_sample[i,sample])])
            center=projection.pixel_to_world(u,v).icrs
            missing.append(dict(shassaXY=[u,v],shassaCenterIcrsDeg=[float(center.ra.deg),float(center.dec.deg)],
                                representativeGridXY=[float(xs[i]),float(ys[i])],
                                eligibleSamples=int(n0[i]),samplesWithOneOrMore=int(n1[i]),
                                samplesWithTwoOrMore=int(n2[i]),candidateFineCells=len(indices),
                                minAdditionalVisits=min_visits,minNewSampleObservations=deficit(i),
                                samplesIcrsDegAndExistingVisitCount=positions))
        once=sum(row["minAdditionalVisits"]==1 for row in missing)
        if len(slots)!=297 or already!=221 or once!=27 or len(missing)!=76:
            raise ValueError("DEFICIT_ANCHOR")
        return dict(eligibleShassaPixels=len(slots),alreadyUsable=already,missing=missing,
                    recoverableWithIdealSingleVisit=once,requiresAtLeastTwoNewVisits=len(missing)-once)
    return locate


def main(root,work,assets,science,mask_folder):
    source=pinned(root,DRIVER).decode("utf-8-sig")
    previous=json.loads(pinned(root,BASE))
    evidence={}
    locate=locator(pinned(root,REF))

    def collect(np,tools,visits,sky,common,xs,ys,targets,bands):
        evidence.update(locate(np,tools,visits,sky,common,xs,ys,targets,bands))

    hook="            output.update(extended_callback(np,tools,nvisits,sky,common,xs,ys,targets,bands))"
    source=patch(source,hook,hook+"\n            collect(np,tools,nvisits,sky,common,xs,ys,targets,bands)")
    scope=dict(__name__="m20_deficit",collect=collect)
    exec(compile(source,str(root/DRIVER),"exec"),scope)
    actual=scope["broaden"](root,work,assets,science,mask_folder)
    if actual!=previous:
        raise ValueError("SIX_VISIT_REPLAY")
    return dict(schema="BKL046_M20_4ARCSEC_REPEAT_COVERAGE_DEFICIT_V1",pins=PINS,
                targetShassaPixels=250,minValidSamples=20,minRepeatVisits=2,
                ceilingWithOneIdealNewVisit=evidence["alreadyUsable"]+evidence["recoverableWithIdealSingleVisit"],
                result=evidence,scienceRun=False,scientificClosures=0,nativeExecutions=0)


if __name__=="__main__":
    report=main(*(Path(item) for item in sys.argv[1:6]))
    with Path(sys.argv[6]).open("x",encoding="utf-8",newline="\n") as out:
        json.dump(report,out,sort_keys=True,indent=2,allow_nan=False)
        out.write("\n")
