"""Conditional paired stellar aperture measurements on one registered grid."""
import math
import numpy as np


class PairDomainError(ValueError):
    pass


def paired_apertures(reference,treated,reference_dq,treated_dq,*,radii=(3,7),annulus=(8,12),minimum=.75):
    inner,outer=annulus
    shape=(2*outer+1,2*outer+1)
    if (any(np.shape(p)!=shape for p in (reference,treated,reference_dq,treated_dq)) or
            any(not np.issubdtype(p.dtype,np.integer) for p in (reference_dq,treated_dq)) or
            any(np.any(p<0) or np.any(p>65535) for p in (reference_dq,treated_dq)) or
            not 0<minimum<=1 or not 0<min(radii)<=max(radii)<inner<=outer):
        raise PairDomainError("PAIR_INPUT_GEOMETRY_OR_MASK")
    dy,dx=np.mgrid[-outer:outer+1,-outer:outer+1]
    distance2=dx*dx+dy*dy
    ring=(distance2>=inner*inner)&(distance2<=outer*outer)
    finite=np.isfinite(reference)&np.isfinite(treated)
    merged=reference_dq.astype(np.uint16)|treated_dq.astype(np.uint16)
    aperture_good=finite&((merged & np.uint16(0xffff ^ 2050))==0)
    if not np.all(aperture_good[distance2<=max(radii)**2]):
        raise PairDomainError("PAIR_APERTURE_INCOMPLETE")
    sky=ring&finite&(merged==0)
    sky_support=int(sky.sum())
    sky_total=int(ring.sum())
    if sky_support<math.ceil(minimum*sky_total):
        raise PairDomainError("PAIR_SKY_SUPPORT")
    levels=[float(np.median(image[sky])) for image in (reference,treated)]
    if not all(math.isfinite(x) for x in levels):
        raise PairDomainError("PAIR_SKY_NOT_FINITE")
    outputs={}
    for radius in radii:
        aperture=distance2<=radius*radius
        flux=[float(np.sum(image[aperture]-level,dtype=np.float64))
              for image,level in zip((reference,treated),levels,strict=True)]
        if any(not math.isfinite(x) or x<=0 for x in flux):
            raise PairDomainError("PAIR_NONPOSITIVE_FLUX")
        outputs[str(radius)]=dict(referenceDn=flux[0],treatedDn=flux[1],
                                  fractionalChange=flux[1]/flux[0]-1)
    return dict(skySupport=sky_support,skyTotal=sky_total,flux=outputs)
