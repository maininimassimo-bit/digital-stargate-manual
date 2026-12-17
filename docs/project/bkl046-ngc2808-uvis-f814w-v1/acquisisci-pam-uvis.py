from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
from urllib.request import urlopen
sys.path.insert(0,r"O:\BKL046-ACS-WFC-runtime-7.2.0")
from astropy.io import fits
import numpy as np
base=Path(__file__).resolve().parent
leaf="https://www.stsci.edu/files/live/sites/www/files/home/hst/instrumentation/wfc3/data-analysis/pixel-area-maps/_documents/"
def get(chip):
    file=f"UVIS{chip}wfc3_map.fits"
    path=base/file
    url=leaf+file
    if path.exists():
        data=path.read_bytes()
    else:
        with urlopen(url,timeout=35) as f:
            assert f.geturl().endswith("/"+file)
            data=f.read(40000001)
    assert 0<len(data)<40000001
    with fits.open(BytesIO(data),memmap=False) as h:
        h.verify("exception")
        index,a=next((i,x.data) for i,x in enumerate(h) if x.data is not None)
        assert a.ndim==2 and np.isfinite(a).all() and (a>0).all()
        shape=list(a.shape)
    if not path.exists():
        with path.open("xb") as f:f.write(data)
    return dict(chip=chip,file=file,url=url,hdu=index,sha256=sha256(data).hexdigest(),shape=shape)
rows=list(ThreadPoolExecutor(2).map(get,(1,2)))
with (base/"pam-pins.json").open("x",encoding="utf-8",newline="\n") as f:json.dump(rows,f,indent=2,sort_keys=True)
print(json.dumps(rows))
