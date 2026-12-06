"""Exact polygon-area kernel for a native Square drop under an affine map."""
import numpy as np


def clip_edge(vertices, counts, axis, bound, direction):
    """Clip each live convex polygon against one axis-aligned half-plane."""
    N,capacity,_ = vertices.shape
    slots=np.arange(capacity)[None,:]
    rows=np.arange(N)[:,None]
    previous=vertices[rows,np.where(slots==0,np.maximum(counts[:,None]-1,0),slots-1)]
    active=slots<counts[:,None]
    inside=direction*vertices[:,:,axis]<=bound
    before=direction*previous[:,:,axis]<=bound
    cross=active&(inside!=before)
    keep=active&inside
    insertion=np.cumsum(cross.astype(np.int8)+keep.astype(np.int8),axis=1)
    result=np.zeros_like(vertices)
    i,j=np.nonzero(cross)
    if i.size:
        p=previous[i,j]
        w=vertices[i,j]-p
        fraction=(direction*bound-p[:,axis])/w[:,axis]
        points=p+fraction[:,None]*w
        points[:,axis]=direction*bound
        result[i,insertion[i,j]-1-keep[i,j].astype(np.int8)]=points
    i,j=np.nonzero(keep)
    result[i,insertion[i,j]-1]=vertices[i,j]
    return result,insertion[:,-1]


def areas(centers, candidates, matrix, radius):
    corners=np.array([[-.25,-.25],[.25,-.25],[.25,.25],[-.25,.25]])@matrix.T
    z=np.zeros((len(centers),8,2),dtype=np.float64)
    z[:,:4]=(centers-candidates)[:,None,:]+corners[None,:,:]
    count=np.full(len(z),4,dtype=np.int8)
    for axis,sign in ((0,-1),(0,1),(1,-1),(1,1)):
        z,count=clip_edge(z,count,axis,radius,sign)
    cols=np.arange(z.shape[1])[None,:]
    nxt=z[np.arange(len(z))[:,None],np.where(cols+1<count[:,None],cols+1,0)]
    products=z[:,:,0]*nxt[:,:,1]-z[:,:,1]*nxt[:,:,0]
    return .5*np.abs(np.sum(np.where(cols<count[:,None],products,0),axis=1))


def overlap(xy,matrix,pixfrac):
    """Return sample ordinals, native pixel centers and overlap areas in reference pixels²."""
    if xy.ndim!=2 or xy.shape[1]!=2 or not np.isfinite(xy).all() or len(xy)==0:
        raise ValueError("Invalid reference sample centers")
    determinant=np.linalg.det(matrix)
    if matrix.shape!=(2,2) or not np.isfinite(matrix).all() or not (0<abs(determinant)<16):
        raise ValueError("Unsupported affine transformation")
    if not 0<pixfrac<=1:
        raise ValueError("Invalid Square drop width")
    ext=.25*np.abs(matrix).sum(axis=1)+pixfrac/2
    ex,ey=(int(np.ceil(x)) for x in ext)
    dx,dy=np.meshgrid(np.arange(-ex,ex+1),np.arange(-ey,ey+1))
    candidates=np.floor(xy).astype(np.int64)[:,None,:]+np.column_stack((dx.ravel(),dy.ravel()))[None,:,:]
    sample,candidate=np.nonzero(np.all(np.abs(candidates-xy[:,None,:])<ext[None,None,:],axis=2))
    pixels=candidates[sample,candidate]
    weight=areas(xy[sample],pixels,matrix,pixfrac/2)/abs(determinant)
    if (weight>.25+1e-12).any():
        raise ValueError("Overlap exceeds reference output-pixel area")
    kept=weight>1e-14
    return sample[kept],pixels[kept],weight[kept]


def rgb_support(xy,matrix,pixfrac):
    sample,pixels,weight=overlap(xy,matrix,pixfrac)
    x,y=pixels.T
    color=np.where((x+y)%2==1,1,np.where(y%2==0,0,2))
    return np.bincount(sample*3+color,weights=weight,minlength=len(xy)*3).reshape(len(xy),3)
