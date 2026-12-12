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


def green_offsets(np, raw, dark, black, white, positions, shifts):
    """Estimate a local centroid on native green samples with fixed sky and support."""
    offsets, failures = {}, {}
    h,w=raw.shape
    for key,delta in shifts.items():
        seed=positions[key]+delta
        sx,sy=map(float,seed)
        xx,yy=np.meshgrid(round(sx)+np.arange(-8,9),round(sy)+np.arange(-8,9))
        if xx.min()<0 or yy.min()<0 or xx.max()>=w or yy.max()>=h:
            failures[key]="edge"
            continue
        r2=(xx-sx)**2+(yy-sy)**2
        green=(xx+yy)%2==1
        counts=raw[yy,xx]
        usable=green & (counts>black[yy%2,xx%2]) & (counts<white-16)
        data=counts.astype(float)-dark[yy,xx]
        ring=usable & (r2>=25) & (r2<=49)
        core=usable & (r2<=16)
        if ring.sum()<25 or core.sum()<16 or np.any(green & (r2<=16) & (counts>=white-16)):
            failures[key]="incomplete green support"
            continue
        center=float(np.median(data[ring]))
        sigma=float(1.4826*np.median(np.abs(data[ring]-center)))
        signal=data[core]-center
        if sigma<=0 or signal.max()<12*sigma or signal.sum()<20*sigma*np.sqrt(core.sum()):
            failures[key]="insufficient peak or integrated signal"
            continue
        weights=np.maximum(signal,0)
        observed=np.array([weights@xx[core],weights@yy[core]])/weights.sum()
        if np.linalg.norm(observed-seed)>1.5:
            failures[key]="centroid leaves predefined neighborhood"
            continue
        offsets[key]=observed-positions[key]
    return offsets,failures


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
'''),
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
        ('                black = np.asarray(image.black_level_per_channel)[indices]',
         '''                black = np.asarray(image.black_level_per_channel)[indices]
                observed,failures=measure_green(np,raw,dark,black,int(image.white_level),positions,shifts)
                train=sorted(train_ids & observed.keys())
                chosen=sorted(slots.keys() & observed.keys())
                if len(train)<12 or not chosen:
                    register.append({"member":row["member"],"failuresByOrdinal":failures,
                                     "exclusion":"Insufficient independent measured centroids"})
                    continue
                centered,predicted,check=fit_registration(np,positions,observed,train,chosen)
                register.append({"member":row["member"],"failuresByOrdinal":failures,**check})
                output_slots=[slots[key] for key in chosen]'''),
        ('"usableFrames": used','"attemptedFrames": used,"qualifiedFrames":sum("exclusion" not in row for row in register)'),
        ('"schema": "BKL046_IC1805_SQUARE_SKY_SENSITIVITY_V1"', '"schema": "BKL046_IC1805_SQUARE_MEASURED_CENTROIDS_V2"'),
        ('"results": results, "flatApplied": False, "scientificClosures": 0}',
         '''"results":results,"registration":register,"maxTrainingStars":40,
              "baseMethodSha256":BASE_SHA,"comparisonMethodSha256":COMPARATOR_SHA,
              "nativeGreenCentroidsRemeasured":True,"linearProfileAssumed":False,
              "flatApplied":False,"pixInsightStarted":False,"scientificClosures":0}'''),
    )
    for before,after in replacements:
        if text.count(before)!=1:
            raise ValueError(f"Pinned text anchor differs: {before[:60]}")
        text=text.replace(before,after)
    scope={"__file__":str(SOURCE),"__name__":"fixed_ic1805_source","compare_four":comparator,
           "fit_registration":fit,"measure_green":green_offsets,"VC_LIBS":LIBS,"BASE_SHA":SOURCE_PIN,"COMPARATOR_SHA":M42_PIN}
    exec(compile(text,str(SOURCE),"exec"),scope)
    scope["main"]()


if __name__=="__main__":
    main()