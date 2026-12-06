"""Transfer the held-star registration comparison from M42 to IC 1805."""
from hashlib import sha256
from pathlib import Path
import runpy

ROOT=Path(__file__).parent.parent
SOURCE=ROOT/"BKL046-CFA-IC1805-Square-fondo-20261205/verifica.py"
SOURCE_PIN="77f267402e4f9f969390c4c4973ba81fb6398acd7ae0b9aca7daebf8e61356ab"
M42=ROOT/"BKL046-CFA-M42-Square-registrazione-disgiunta-20261206/verifica.py"
M42_PIN="225822e39287fcb351d657c2da3789bd4bce507c45b47214e55080a1ee4f3bd1"
LIBS={
    "msvcp140.dll":"38ea04a8369a8d578f194d50f9d050cd04821ce09ee1bc92aff755d12e8421ed",
    "vcruntime140.dll":"578472ddb6ca711f866b4b355198989348d7c62348fcc9c314c20aea48f5434f",
    "vcruntime140_1.dll":"68b277fd42d3a482e8284ca3fc0d68644857283b76eaaee33297c6d30b142e4a",
}


def checked(path,pin):
    data=path.read_bytes()
    if sha256(data).hexdigest()!=pin:
        raise ValueError(f"{path.name}: fingerprint differs")
    return data


def fit(np,positions,shift,training,chosen):
    point=positions[training]
    center=point.mean(axis=0)
    span=point.std(axis=0)
    if len(training)<12 or np.any(span<=0) or not len(chosen):
        raise ValueError("Insufficient independent stars")
    def model(ids):
        return np.column_stack((np.ones(len(ids)),(positions[ids]-center)/span))
    y=np.asarray([shift[k] for k in training])
    coef,_,rank,sing=np.linalg.lstsq(model(training),y,rcond=None)
    if rank!=3 or sing[0]/sing[-1]>50:
        raise ValueError("Affine stellar fit is ill-conditioned")
    predicted=model(chosen)@coef
    actual=np.asarray([shift[k] for k in chosen])
    distance=np.linalg.norm(actual-predicted,axis=1)
    return positions[chosen]+actual,positions[chosen]+predicted,dict(
        trainingCount=len(training),heldOrdinals=chosen,heldNativePixelResidual=distance.tolist(),
        medianHeldPixelResidual=float(np.median(distance)),maximumHeldPixelResidual=float(np.max(distance)))


def main():
    text=checked(SOURCE,SOURCE_PIN).decode("utf-8").replace("\r\n","\n")
    checked(M42,M42_PIN)
    comparator=runpy.run_path(str(M42))["quantify"]
    replacements=(
        ('    compare = runpy.run_path(str(sky))["compare"]','    compare = compare_four'),
        ('    handles = [os.add_dll_directory(str(d)) for d in (installed / "rawpy", vc)]',
         '''    for name,pin in VC_LIBS.items():
        pinned(vc/name,pin)
    handles = [os.add_dll_directory(str(d)) for d in (installed / "rawpy", vc)]'''),
        ('    seen = {key: [0, 0] for key in ids}', '''    train_ids=set(split["trainingStars"])
    seen = {key: [0, 0] for key in set(ids) | train_ids}
    if len(seen)!=72 or set(seen)!=set(support_by_id):
        raise ValueError("Full disjoint-shift cohort differs")
    register=[]'''),
        ('    totals = {width: [np.zeros((len(ids), 3, len(x))), np.zeros((len(ids), 3, len(x)))] for width in (.7, 1.0)}',
         '''    totals = {(width,kind):[np.zeros((len(ids),3,len(x))),np.zeros((len(ids),3,len(x)))]
              for width in (.7,1.0) for kind in ("centroid","affine")}'''),
        ('''            group = []
            for key in registration["testOrdinals"]:
                if key in slots:
                    count = seen[key][half]
                    shift = support_by_id[key]["shiftsByHalf"][half][count]
                    group.append((slots[key], positions[key]+shift))
                    seen[key][half] += 1
            if not group:
                continue''',
         '''            shifts={}
            for key in registration["testOrdinals"]:
                if key in seen:
                    count=seen[key][half]
                    shifts[key]=support_by_id[key]["shiftsByHalf"][half][count]
                    seen[key][half]+=1
            chosen=sorted(slots.keys() & shifts.keys())
            if not chosen:
                continue
            train=sorted(train_ids & shifts.keys())
            centered,predicted,check=fit_registration(np,positions,shifts,train,chosen)
            register.append({"member":row["member"],**check})
            output_slots=[slots[key] for key in chosen]'''),
        ('''                for start in range(0, len(group), 4):
                    selected = group[start:start+4]
                    chosen = [slot for slot, xy in selected]
                    coords = np.asarray([xy for slot, xy in selected])
                    for width, (flux_sum, weight) in totals.items():
                        dw, df = methods["accumulate"](np, kernel["axis"], coords, raw, dark, black,
                                                       int(image.white_level), width, x, y)
                        flux_sum[chosen] += df
                        weight[chosen] += dw''',
         '''                for start in range(0,len(output_slots),4):
                    sl=slice(start,start+4)
                    output_group=output_slots[sl]
                    for (width,kind),(flux_sum,weight) in totals.items():
                        coords=(centered if kind=="centroid" else predicted)[sl]
                        dw,df=methods["accumulate"](np,kernel["axis"],coords,raw,dark,black,
                                                     int(image.white_level),width,x,y)
                        flux_sum[output_group]+=df
                        weight[output_group]+=dw'''),
        ('for key in ids):\n        raise ValueError("Held registration associations differ")',
         'for key in seen):\n        raise ValueError("Disjoint registration associations differ")'),
        ('    results = compare(np, totals[.7], totals[1.0], dist2 <= 49, None, np.ones(len(ids), dtype=bool))',
         '    results = compare(np,totals,dist2<=49,(dist2>=169)&(dist2<=361),np.ones(len(ids),dtype=bool),ids)'),
        ('"schema": "BKL046_IC1805_SQUARE_SKY_SENSITIVITY_V1"', '"schema": "BKL046_IC1805_SQUARE_HELD_AFFINE_SENSITIVITY_V1"'),
        ('"results": results, "flatApplied": False, "scientificClosures": 0}',
         '''"results":results,"registration":register,"maxTrainingStars":40,
              "baseMethodSha256":BASE_SHA,"comparisonMethodSha256":COMPARATOR_SHA,
              "flatApplied":False,"pixInsightStarted":False,"scientificClosures":0}'''),
    )
    for before,after in replacements:
        if text.count(before)!=1:
            raise ValueError(f"Pinned text anchor differs: {before[:60]}")
        text=text.replace(before,after)
    scope={"__file__":str(SOURCE),"__name__":"fixed_ic1805_source","compare_four":comparator,
           "fit_registration":fit,"VC_LIBS":LIBS,"BASE_SHA":SOURCE_PIN,"COMPARATOR_SHA":M42_PIN}
    exec(compile(text,str(SOURCE),"exec"),scope)
    scope["main"]()


if __name__=="__main__":
    main()