"""Diagnostic row amplitudes with separate handling of dark and monitored flat inputs."""
import numpy as np
from scipy.fft import dct

def analyze(kind, frames, template, edge=64):
    """Report one calibrated sensor geometry and one homogeneous acquisition block."""
    data=np.asarray(frames,dtype=float)
    ref=np.asarray(template,dtype=float)
    if (kind not in ("DARK","FLAT") or data.ndim!=3 or data.shape[0]<4 or ref.ndim!=1
            or type(edge) is not int or edge<1 or ref.shape[0]!=data.shape[1]
            or min(data.shape[1:])<=2*edge+256
            or not np.isfinite(data).all()
            or not np.isfinite(ref).all()):
        raise ValueError("F06_ROW_DIAGNOSTIC_GEOMETRY")
    reference = ref[edge:-edge].copy()
    reference -= reference.mean()
    ctemplate=dct(reference,type=2,norm="ortho")
    k=np.arange(reference.size)
    broad=(k>0)&(k<=2*len(reference)/256)
    bands={"allRows":k>0,"atLeast256Rows":broad,"under256Rows":k>2*len(reference)/256}
    phases={"originalAdu":data}
    means=data[:,edge:-edge,edge:-edge].mean(axis=(1,2))
    if kind=="FLAT":
        if np.any(means<=0):
            raise ValueError("F06_ROW_DIAGNOSTIC_FLAT_MEAN")
        phases["commonInteriorMeanAdu"]=data*(np.median(means)/means)[:,None,None]
    results={}
    for norm,values in phases.items():
        first=values[0]-np.median(values[1:],axis=0)
        pairs=[values[index]-values[index+1] for index in range(1,len(values)-1,2)]
        def projected(image):
            row=image.mean(axis=1)[edge:-edge]
            c=dct(row-row.mean(),type=2,norm="ortho")
            result={}
            for name,mask in bands.items():
                reference=ctemplate[mask]
                norm2=float(reference@reference)
                result[name]=float((c[mask]@reference)/norm2) if norm2>1e-20 else None
            return result
        results[norm]=dict(firstMinusLaterMedian=projected(first),
                           disjointLaterPairs=[projected(pair) for pair in pairs])
    return dict(kind=kind,edgeRows=edge,scaleCutRows=256,interiorMeansAdu=means.tolist(),
                variants=results,causalRuleQualified=False,calibrationWritten=False)

