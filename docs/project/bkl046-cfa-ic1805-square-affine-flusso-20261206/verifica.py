"""Apply the full affine Square overlap on the independent IC 1805 field."""
from hashlib import sha256
from pathlib import Path

ROOT=Path(__file__).parent.parent
IC=ROOT/"BKL046-CFA-IC1805-Square-registrazione-disgiunta-20261206/verifica-centroidi.py"
IC_SHA="fe180ee01db05023bb20c4b9e1c4fc04b345db9c9562a6923a3b95e74bb28d4d"
M42=ROOT/"BKL046-CFA-M42-Square-affine-flusso-20261206/verifica.py"
M42_SHA="ddbc813ab2338415d30a78afe005ddc4df146658e3e3de4a89a98be0e1f1e00e"
SQUARE=ROOT/"BKL046-CFA-Square-geometria-affine-20261206/square.py"
SQUARE_SHA="2bfc67c8b1af52ff2d8a0c80485071e3719815204ca22786c724ccf0098dc7cc"


def checked(path,pin):
    content=path.read_bytes()
    if sha256(content).hexdigest()!=pin:
        raise ValueError(f"{path.name}: fingerprint differs")
    return content.decode("utf-8").replace("\r\n","\n")


def replace(text,old,new):
    if text.count(old)!=1:
        raise ValueError(f"Frozen integration anchor differs: {old[:80]}")
    return text.replace(old,new)


def main():
    m42=replace(checked(M42,M42_SHA),
        '''        if not usable:
            raise ValueError(f"No paired photometry in {channel}")''',
        '''        if not usable:
            results[channel]={"compared":0,"excluded":len(rows),"sources":rows}
            continue''')
    flux={"__file__":str(M42),"__name__":"fixed_affine_raw_flux"}
    exec(compile(m42,str(M42),"exec"),flux)

    def geometry_fit(np, reference, offsets, training, held):
        observed=reference.copy()
        for idx,delta in offsets.items():
            observed[idx]+=delta
        measured,predicted,report=fit_original(np,reference,offsets,training,held)
        train=np.zeros(len(reference),dtype=bool)
        train[training]=True
        fit,matrix=flux["matrix_fit"](np,reference,observed,train)
        if not np.allclose(fit[held],predicted,rtol=0,atol=1e-10):
            raise ValueError("Center-only reference does not reproduce")
        report.update(linearMap=matrix.tolist(),determinant=float(np.linalg.det(matrix)))
        return matrix,predicted,report

    geometry=checked(SQUARE,SQUARE_SHA)
    ic=checked(IC,IC_SHA)
    for old,new in (
        ('comparator=runpy.run_path(str(M42))["quantify"]','comparator=affine_photometry'),
        ('for width in (.7,1.0) for kind in ("centroid","affine")',
         'for width in (.7,1.0) for kind in ("centerOnly","fullAffine")'),
        ('''                        coords=(centered if kind=="centroid" else predicted)[sl]
                        dw,df=methods["accumulate"](np,kernel["axis"],coords,raw,dark,black,
                                                     int(image.white_level),width,x,y)''',
         '''                        coords=predicted[sl]
                        if kind=="centerOnly":
                            dw,df=methods["accumulate"](np,kernel["axis"],coords,raw,dark,black,
                                                         int(image.white_level),width,x,y)
                        else:
                            dw,df=affine_accrue(np,square["overlap"],coords,centered,raw,dark,black,
                                                 int(image.white_level),width,x,y)'''),
        ('    register=[]\'\'\'),','''    register=[]
    square={"__name__":"fixed_square"}
    exec(compile(SQUARE_KERNEL,"square.py","exec"),square)\'\'\'),'''),
        ('BKL046_IC1805_SQUARE_MEASURED_CENTROIDS_V2','BKL046_IC1805_SQUARE_FULL_AFFINE_APERTURE_FLUX_V1'),
        ('"baseMethodSha256":BASE_SHA,"comparisonMethodSha256":COMPARATOR_SHA,',
         '"baseMethodSha256":BASE_SHA,"comparisonMethodSha256":COMPARATOR_SHA,\n'
         '              "affineKernelSha256":SQUARE_PIN,"affineFluxSha256":RAW_AFFINE_PIN,'),
        ('"fit_registration":fit,"measure_green":green_offsets,',
         '"fit_registration":geometry_fit,"measure_green":green_offsets,"affine_accrue":affine_accrue,'
         '"SQUARE_KERNEL":SQUARE_KERNEL,"SQUARE_PIN":SQUARE_PIN,"RAW_AFFINE_PIN":RAW_AFFINE_PIN,'),
    ):
        ic=replace(ic,old,new)
    scope={"__name__":"fixed_ic1805_source","__file__":str(IC),"affine_photometry":flux["report_flux"],
           "affine_accrue":flux["accrue"],"geometry_fit":geometry_fit,"SQUARE_KERNEL":geometry,
           "SQUARE_PIN":SQUARE_SHA,"RAW_AFFINE_PIN":M42_SHA}
    exec(compile(ic,str(IC),"exec"),scope)
    fit_original=scope["fit"]
    scope["main"]()


if __name__=="__main__":
    main()
