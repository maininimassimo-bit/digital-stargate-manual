import hashlib,json,sys
import numpy as np
from pathlib import Path
protocol=json.loads(Path(sys.argv[1]).read_bytes())
data=Path(sys.argv[2]).read_bytes()
assert hashlib.sha256(data).hexdigest()==protocol['inputSha256']
from io import BytesIO
with np.load(BytesIO(data),allow_pickle=False) as arrays:
    a=arrays['conditionalCovariance']
n=protocol['sampleCount']; threshold=protocol['tolerance']
assert a.shape==(n,n) and np.isfinite(a).all()
symmetric=(a+a.T)/2
eigen=np.linalg.eigvalsh(symmetric)
relative=eigen/np.max(np.abs(eigen))
sv=np.linalg.svd(symmetric,compute_uv=False)
normalized_sv=sv/sv[0]
positive=int(np.count_nonzero(relative>threshold))
negative=int(np.count_nonzero(relative<-threshold))
null=n-positive-negative
rank=int(np.count_nonzero(normalized_sv>threshold))
assert rank==positive<=protocol['upperRank'] and negative==0
print(json.dumps(dict(numpy=np.__version__,positive=positive,nearZero=null,negative=negative,
     svdRank=rank,minimumRelative=float(relative[0]),
     smallestAcceptedRelative=float(relative[-positive]),
     largestRejectedAbsRelative=float(np.max(np.abs(relative[:null]))),
     svdSmallestAcceptedRelative=float(normalized_sv[rank-1]),
     svdLargestRejectedRelative=float(normalized_sv[rank]))))
