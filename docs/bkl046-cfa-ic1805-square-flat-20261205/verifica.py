"""Sensitivity of the paired IC 1805 Square measurement to a provisional flat."""
import hashlib
from pathlib import Path
import runpy

ROOT=Path(__file__).parent.parent
SOURCE=ROOT/"BKL046-CFA-IC1805-Square-fondo-20261205/verifica.py"
SOURCE_PIN="77f267402e4f9f969390c4c4973ba81fb6398acd7ae0b9aca7daebf8e61356ab"
FLAT_M42=ROOT/"BKL046-CFA-M42-Square-flat-20261205/verifica.py"
FLAT_M42_PIN="f08782b4e5edd2741036b92d1f3263f451564161a90b9cadf0114fba1563ceb9"


def read(path,pin):
    raw=path.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=pin:
        raise ValueError(f"Pin differs for {path.name}")
    return raw.decode("utf-8").replace("\r\n","\n")


def replace(text,pairs):
    for start,end in pairs:
        if text.count(start)!=1:
            raise ValueError(f"Anchor differs: {start[:40]}")
        text=text.replace(start,end)
    return text


def methods(path):
    if path.name!="verifica.py" or path.parent.name!="BKL046-CFA-M42-Square-flusso-appaiato-20261205":
        return runpy.run_path(str(path))
    pin="4e2327d3037e59dcad5c110547b3421afc7746e375853a21c3a17aac4f228f56"
    old=read(path,pin)
    code=replace(old,(
        ("width, x0, y0):", "width, x0, y0, flat):"),
        ("    labels=(x+y)%2","""    if flat is not None:
        sensitivity=flat[y_clip,x_clip]
        valid &= np.isfinite(sensitivity)
        values=np.divide(values,sensitivity,out=np.zeros_like(values),where=valid)
    labels=(x+y)%2"""),
    ))
    scope={"__file__":str(path),"__name__":"pinned_flux_geometry"}
    exec(compile(code,str(path),"exec"),scope)
    return scope


def build_flat(np,archive,rows,open_raw):
    if len(rows)!=17:
        raise ValueError("Flat cohort differs")
    normalized=np.empty((17,2602,3908),dtype=np.float32)
    offsets=[]
    for frame,row in enumerate(rows):
        with open_raw(archive,row,(100,25,10)) as image:
            visible,full=image.raw_image_visible,image.raw_image
            if (image.sizes.top_margin,image.sizes.left_margin,visible.shape)!=(18,30,(2602,3908)):
                raise ValueError("Masked margin differs")
            offsets.append([])
            for y,x in ((0,0),(0,1),(1,0),(1,1)):
                first=np.median(full[18+y:2620:2,4+x:16:2])
                second=np.median(full[18+y:2620:2,16+x:28:2])
                offset=(first+second)/2
                level=np.median(visible[1236+y:1332:2,1900+x:1996:2])-offset
                if level<=0:
                    raise ValueError("Invalid central flat level")
                pixels=visible[y::2,x::2]
                normalized[frame,y::2,x::2]=np.where(pixels<image.white_level-16,
                                                       (pixels.astype(np.float32)-offset)/level,np.nan)
                offsets[-1].append([float(first),float(second),float(level)])
    result=np.empty(normalized.shape[1:],dtype=np.float32)
    for begin in range(0,2602,32):
        result[begin:begin+32]=np.median(normalized[:,begin:begin+32],axis=0)
    good=np.isfinite(result)&(result>.25)&(result<4)
    if not good.any():
        raise ValueError("Invalid flat")
    report={"frames":len(rows),"regionMediansAndNormalizationAdu":offsets,
            "rejectedDetectorPixels":int((~good).sum()),
            "acceptedSensitivityRange":[float(result[good].min()),float(result[good].max())],
            "matchedDarkFlatAvailable":False}
    return np.where(good,result,np.nan),report


def main():
    read(FLAT_M42,FLAT_M42_PIN)
    variation=runpy.run_path(str(FLAT_M42))["variation"]
    raw=read(SOURCE,SOURCE_PIN)
    code=replace(raw,(
        ('methods = runpy.run_path(str(flux))','methods = flux_methods(flux)'),
        ('def read_image(archive, row):','def read_image(archive, row, expected=(800,60,1)):'),
        ('!= (800, 60, 1):','!= expected:'),
        ('totals = {width: [np.zeros((len(ids), 3, len(x))), np.zeros((len(ids), 3, len(x)))] for width in (.7, 1.0)}',
         'totals = {(width,applied):[np.zeros((len(ids),3,len(x))),np.zeros((len(ids),3,len(x)))] for width in (.7,1.0) for applied in (False,True)}'),
        ('        del darks','        del darks\n        flat,flat_report=build_flat(np,archive,capture["inputs"]["flats"],read_image)'),
        ('for width, (flux_sum, weight) in totals.items():','for (width,applied),(flux_sum,weight) in totals.items():'),
        ('int(image.white_level), width, x, y)','int(image.white_level),width,x,y,flat if applied else None)'),
        ('compare(np, totals[.7], totals[1.0], dist2 <= 49, None, np.ones(len(ids), dtype=bool))',
         'variation(np,totals,dist2<=49,(dist2>=169)&(dist2<=361),np.ones(len(ids),dtype=bool))'),
        ('BKL046_IC1805_SQUARE_SKY_SENSITIVITY_V1','BKL046_IC1805_SQUARE_PROVISIONAL_FLAT_V1'),
        ('"flatApplied": False','"flat":flat_report,"flatQualified":False'),
    ))
    scope={"__file__":str(SOURCE),"__name__":"pinned_heart_geometry","flux_methods":methods,
           "build_flat":build_flat,"variation":variation}
    exec(compile(code,str(SOURCE),"exec"),scope)
    scope["main"]()


if __name__=="__main__":
    main()