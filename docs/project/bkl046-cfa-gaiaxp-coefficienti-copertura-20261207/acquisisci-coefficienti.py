"""Read the Gaia DR3 coefficient catalogue for the exact archived field crossmatch."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import re
import sys
import urllib.parse as parse
import urllib.request as request

output=Path(sys.argv[1])
sys.path.insert(0,"O:/BKL046-ACS-WFC-runtime-7.2.0")
from astropy.io.votable import parse as parse_votable
import numpy as np

source=Path("O:/BKL046-CFA-fase-Gaia-XP-v1/gaia.json").read_bytes()
assert sha256(source).hexdigest()=="a7f6cf854bd974f6eda3f37efbb3908897f1fdae394b52cab12273452aaeca08"
source=json.loads(source)
fields=("IC1805","M8M20")
samples={field:{row["sourceId"] for row in source[field]["rows"]} for field in fields}
selected=set.union(*samples.values())
assert len(selected)==sum(map(len,samples.values())) and all(re.fullmatch(r"[1-9][0-9]{0,18}",i) for i in selected)
columns=["source_id","solution_id"]
for band in ("bp","rp"):
    columns.extend(band+"_"+key for key in ("n_parameters","n_relevant_bases","basis_function_id","coefficients",
                                            "coefficient_errors","coefficient_correlations","standard_deviation"))
adql="SELECT "+",".join(columns)+" FROM gaiadr3.xp_continuous_mean_spectrum WHERE source_id IN ("+",".join(sorted(selected))+")"
params=parse.urlencode(dict(REQUEST="doQuery",LANG="ADQL",FORMAT="votable",MAXREC=len(selected)+1,QUERY=adql))
services={"ari":"https://gaia.ari.uni-heidelberg.de/dr3_tap/sync"}


def retrieve(name,url):
    try:
        req=request.Request(url+"?"+params,headers={"Accept":"application/x-votable+xml"})
        with request.urlopen(req,timeout=22) as result:
            raw=result.read(12*1024**2+1)
            if result.headers.get_content_type()=="text/html":
                return dict(service=name,error="NonVOTableResponse",maintenance=b"maintenance" in raw,httpStatus=result.status)
            assert result.status==200 and len(raw)<=12*1024**2
    except Exception as exc:
        return dict(service=name,error=type(exc).__name__,httpStatus=getattr(exc,"code",None))
    try:
        doc=parse_votable(BytesIO(raw))
        statuses=[info.value for info in [*doc.infos,*(i for r in doc.resources for i in r.infos)]
                  if info.name=="QUERY_STATUS"]
        if any(value!="OK" for value in statuses):
            return dict(service=name,queryStatuses=statuses)
        table=doc.get_first_table().to_table()
        assert set(table.colnames)==set(columns)
        ids=[str(row["source_id"]) for row in table]
        assert len(set(ids))==len(ids) and set(ids)<=selected
        eigmin={band:1.0 for band in ("bp","rp")}
        for row in table:
            for band in ("bp","rp"):
                n=int(row[band+"_n_parameters"])
                values=np.asarray(row[band+"_coefficients"],dtype=float)
                errors=np.asarray(row[band+"_coefficient_errors"],dtype=float)
                packed=np.asarray(row[band+"_coefficient_correlations"],dtype=float)
                assert n==55 and len(values)==len(errors)==n and len(packed)==n*(n-1)//2
                assert np.isfinite(values).all() and np.isfinite(errors).all() and np.all(errors>0)
                assert 0<float(row[band+"_standard_deviation"])<float("inf")
                assert np.isfinite(packed).all() and np.max(np.abs(packed))<=1
                corr=np.eye(n)
                # The archive uses upper triangle column-major, equivalent to lower triangle row-major.
                ii=np.tril_indices(n,-1)
                corr[ii]=packed
                corr[(ii[1],ii[0])]=packed
                eigmin[band]=min(eigmin[band],float(np.linalg.eigvalsh(corr)[0]))
        if ids:
            with (output/(name+"-calibration.vot")).open("xb") as file:
                file.write(raw)
        return dict(service=name,rows=len(ids),sha256=sha256(raw).hexdigest(),
                    fieldCoverage={field:len(set(ids)&samples[field]) for field in fields},
                    minCorrelationEigenvalue=eigmin,
                    coefficientArraysVerified=True,positiveSolutionStandardDeviation=True)
    except Exception as exc:
        return dict(service=name,error=type(exc).__name__,bytes=len(raw))


with ThreadPoolExecutor(max_workers=2) as pool:
    responses=list(pool.map(lambda item:retrieve(*item),services.items()))
print(json.dumps(dict(schema="BKL046_GAIA_DR3_XP_COEFFICIENT_COVERAGE_V1",
    expected={key:len(value) for key,value in samples.items()},responses=responses,
    fullCovariancePropagated=False,nativeExecutions=0,scientificClosures=0)))
